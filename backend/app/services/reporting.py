from datetime import datetime, timezone
from html import escape
from io import BytesIO
from uuid import uuid4

from pydantic import BaseModel, Field
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Flowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.services.gemini_assessment import AssessmentResponse, EvidenceReference, ValidatedFinding

NAVY = colors.HexColor("#12344B")
TEAL = colors.HexColor("#087E8B")
RAIN = colors.HexColor("#38BDF8")
PALE = colors.HexColor("#F3F7FA")
BORDER = colors.HexColor("#DCE6ED")


class EvidenceReportRequest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    region_name: str
    geographic_scope: str
    analysis_period: str
    findings: list[ValidatedFinding] = Field(min_length=1)
    evidence: list[EvidenceReference] = Field(min_length=1)
    quality_limitations: list[str] = Field(default_factory=list)
    ai_assessment: AssessmentResponse | None = None


def _styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="JalKicker", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=TEAL, spaceAfter=5, uppercase=True))
    styles.add(ParagraphStyle(name="JalTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=25, leading=30, textColor=NAVY, spaceAfter=8))
    styles.add(ParagraphStyle(name="JalHeading", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=15, leading=19, textColor=NAVY, spaceBefore=16, spaceAfter=8))
    styles.add(ParagraphStyle(name="JalBody", parent=styles["BodyText"], fontSize=9.5, leading=14, textColor=NAVY))
    styles.add(ParagraphStyle(name="JalMuted", parent=styles["BodyText"], fontSize=8.5, leading=12, textColor=colors.HexColor("#64748B")))
    styles.add(ParagraphStyle(name="JalMetric", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=NAVY))
    return styles


def _metric(label: str, value: str, styles) -> Table:
    cell = [Paragraph(escape(label), styles["JalMuted"]), Spacer(1, 3), Paragraph(escape(value), styles["JalMetric"])]
    table = Table([[cell]], colWidths=[55 * mm])
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), PALE), ("BOX", (0, 0), (-1, -1), .5, BORDER), ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 9)]))
    return table


def _format_measurement(item: EvidenceReference) -> str:
    return "—" if item.value is None else f"{item.value:.2f} {item.unit or ''}".strip()


class DistrictMap(Flowable):
    def __init__(self, features, selected_name):
        super().__init__(); self.features,self.selected_name=features,selected_name;self.width,self.height=176*mm,82*mm
    def draw(self):
        c=self.canv;w,h=self.width,self.height;c.setFillColor(PALE);c.setStrokeColor(BORDER);c.roundRect(0,0,w,h,4*mm,fill=1,stroke=1);c.setFillColor(NAVY);c.setFont('Helvetica-Bold',10);c.drawString(6*mm,h-7*mm,'JalSetu pilot districts — geographical context')
        rings=[]
        for feature in self.features:
            geometry=feature.get('geometry') or {}; coords=geometry.get('coordinates',[]); polys=[coords] if geometry.get('type')=='Polygon' else coords
            for poly in polys:
                if poly: rings.append((feature,poly[0]))
        pts=[p for _,ring in rings for p in ring]
        if not pts: return
        xs,ys=[p[0] for p in pts],[p[1] for p in pts]; minx,maxx,miny,maxy=min(xs),max(xs),min(ys),max(ys); scale=min((w-20*mm)/(maxx-minx),(h-23*mm)/(maxy-miny)); ox=(w-(maxx-minx)*scale)/2;oy=9*mm+(h-23*mm-(maxy-miny)*scale)/2
        labelled=set()
        for feature,ring in rings:
            name=feature.get('properties',{}).get('district',''); path=c.beginPath()
            for i,(x,y) in enumerate(ring):
                (path.moveTo if i==0 else path.lineTo)(ox+(x-minx)*scale,oy+(y-miny)*scale)
            path.close();c.setFillColor(TEAL if name==self.selected_name else colors.HexColor('#CBD5E1'));c.setStrokeColor(colors.white);c.drawPath(path,fill=1,stroke=1)
            if ring and name not in labelled:
                labelled.add(name); cx=sum(p[0] for p in ring)/len(ring);cy=sum(p[1] for p in ring)/len(ring);c.setFillColor(NAVY);c.setFont('Helvetica',6.5);c.drawCentredString(ox+(cx-minx)*scale,oy+(cy-miny)*scale,name)
        c.setFillColor(colors.HexColor('#64748B'));c.setFont('Helvetica',6.5);c.drawString(6*mm,4*mm,'Boundary source: JalSetu pilot district boundary dataset. Highlighted district is not a state-wide map.')


class OverlayMap(Flowable):
    def __init__(self, overlay, district, water):
        super().__init__();self.overlay,self.district,self.water=overlay,district,water;self.width,self.height=176*mm,108*mm
    def draw(self):
        c=self.canv;w,h=self.width,self.height;c.setFillColor(colors.white);c.setStrokeColor(BORDER);c.roundRect(0,0,w,h,4*mm,fill=1,stroke=1);c.setFillColor(NAVY);c.setFont('Helvetica-Bold',10);c.drawString(6*mm,h-7*mm,'Selected-month JRC classified water overlay')
        if not self.overlay:
            c.setFillColor(colors.HexColor('#64748B'));c.setFont('Helvetica',9);c.drawCentredString(w/2,h/2,'No generated JRC overlay matches this district and observation period.');return
        image=ImageReader(self.overlay['file_path']);iw,ih=image.getSize(); maxw,maxh=w-16*mm,h-27*mm; scale=min(maxw/iw,maxh/ih);dw,dh=iw*scale,ih*scale;c.drawImage(image,(w-dw)/2,11*mm,dw,dh,mask='auto')
        c.setFillColor(colors.HexColor('#136E9E'));c.rect(7*mm,5*mm,3*mm,3*mm,fill=1,stroke=0);c.setFillColor(colors.HexColor('#64748B'));c.setFont('Helvetica',6.5);c.drawString(12*mm,5*mm,'Detected water');c.setFillColor(colors.HexColor('#828282'));c.rect(45*mm,5*mm,3*mm,3*mm,fill=1,stroke=0);c.setFillColor(colors.HexColor('#64748B'));c.drawString(50*mm,5*mm,'No observation');c.drawRightString(w-7*mm,5*mm,f"{self.overlay['observation_date']} · JRC Global Surface Water v1.5 · {self.water.value:.2f} {self.water.unit}")


class EvidenceChart(Flowable):
    def __init__(self, title: str, unit: str, points: list[tuple[str, float]], color, selected: str | None = None, bars: bool = False, note: str | None = None):
        super().__init__(); self.title, self.unit, self.points, self.color, self.selected, self.bars, self.note = title, unit, points, color, selected, bars, note; self.width, self.height = 176 * mm, 70 * mm
    def draw(self):
        c=self.canv; w,h=self.width,self.height; left,bottom,right,top=12*mm,12*mm,4*mm,13*mm; pw,ph=w-left-right,h-bottom-top
        c.setFillColor(colors.white); c.setStrokeColor(BORDER); c.roundRect(0,0,w,h,4*mm,fill=1,stroke=1); c.setFillColor(NAVY); c.setFont('Helvetica-Bold',10); c.drawString(6*mm,h-7*mm,self.title); c.setFont('Helvetica',7); c.setFillColor(colors.HexColor('#64748B')); c.drawRightString(w-6*mm,h-7*mm,self.unit)
        if not self.points:
            c.setFillColor(colors.HexColor('#64748B')); c.drawCentredString(w/2,h/2,'No compatible observations available.'); return
        values=[v for _,v in self.points]; lo,hi=min(values),max(values); pad=(hi-lo)*.1 or 1; lo=max(0,lo-pad) if self.bars else lo-pad; hi+=pad
        for i in range(4):
            y=bottom+ph*i/3; c.setStrokeColor(colors.HexColor('#E2E8F0')); c.line(left,y,left+pw,y); c.setFillColor(colors.HexColor('#64748B')); c.setFont('Helvetica',6); c.drawRightString(left-2*mm,y-2,f'{lo+(hi-lo)*i/3:.0f}')
        c.setStrokeColor(colors.HexColor('#94A3B8')); c.line(left,bottom,left,bottom+ph); c.line(left,bottom,left+pw,bottom)
        n=len(self.points)
        for i,(label,value) in enumerate(self.points):
            x=left+(i+.5)*pw/max(n,1) if self.bars else left+(i*pw/max(n-1,1)); y=bottom+(value-lo)/(hi-lo)*ph
            if self.bars:
                c.setFillColor(self.color if label==self.selected else RAIN); c.rect(x-pw/max(n,1)*.32,bottom,pw/max(n,1)*.64,y-bottom,fill=1,stroke=0)
            else:
                if i: c.setStrokeColor(self.color); c.setLineWidth(1.4); c.line(prevx,prevy,x,y)
                if label==self.selected: c.setFillColor(self.color); c.circle(x,y,2.5,fill=1,stroke=0)
                prevx,prevy=x,y
            if i in {0,n-1} or (n<=12 and i%2==0): c.setFillColor(colors.HexColor('#64748B')); c.setFont('Helvetica',6); c.drawCentredString(x,bottom-4*mm,label[2:7] if len(label)>7 else label)
        if self.note: c.setFillColor(colors.HexColor('#64748B')); c.setFont('Helvetica',6.5); c.drawString(6*mm,4*mm,self.note)


class ScatterChart(Flowable):
    def __init__(self, pairs, correlation):
        super().__init__(); self.pairs,self.correlation=pairs,correlation; self.width,self.height=176*mm,70*mm
    def draw(self):
        c=self.canv; w,h=self.width,self.height; l,b,r,t=14*mm,12*mm,5*mm,13*mm; pw,ph=w-l-r,h-b-t; c.setFillColor(colors.white);c.setStrokeColor(BORDER);c.roundRect(0,0,w,h,4*mm,fill=1,stroke=1);c.setFillColor(NAVY);c.setFont('Helvetica-Bold',10);c.drawString(6*mm,h-7*mm,'Rainfall versus detected surface water'); c.setFont('Helvetica',7);c.setFillColor(colors.HexColor('#64748B'));c.drawRightString(w-6*mm,h-7*mm, f'Pearson r: {self.correlation:.3f} · n={len(self.pairs)}' if self.correlation is not None else f'Coverage-screened pairs: {len(self.pairs)}')
        if self.correlation is None: c.drawCentredString(w/2,h/2,'Correlation unavailable: at least 12 screened, nonzero-variance pairs are required.'); return
        xs=[x['rain'].value for x in self.pairs];ys=[x['water'].value for x in self.pairs]; xmin,xmax=min(xs),max(xs);ymin,ymax=min(ys),max(ys); dx=(xmax-xmin) or 1;dy=(ymax-ymin) or 1
        c.setStrokeColor(colors.HexColor('#E2E8F0'))
        for i in range(4): c.line(l,b+ph*i/3,l+pw,b+ph*i/3)
        c.setStrokeColor(colors.HexColor('#94A3B8'));c.line(l,b,l,b+ph);c.line(l,b,l+pw,b)
        c.setFillColor(TEAL)
        for x,y in zip(xs,ys): c.circle(l+(x-xmin)/dx*pw,b+(y-ymin)/dy*ph,2.2,fill=1,stroke=0)
        c.setFillColor(colors.HexColor('#64748B'));c.setFont('Helvetica',6.5);c.drawCentredString(l+pw/2,4*mm,'Monthly rainfall (mm/month) · correlation does not establish causation');c.saveState();c.translate(4*mm,b+ph/2);c.rotate(90);c.drawCentredString(0,0,'Detected water (km²)');c.restoreState()


def generate_evidence_report(request: EvidenceReportRequest, context: dict | None = None) -> tuple[bytes, str]:
    report_id = f"JS-{uuid4().hex[:10].upper()}"
    now = datetime.now(timezone.utc).strftime("%d %B %Y, %H:%M UTC")
    styles = _styles()
    buffer = BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=17 * mm, leftMargin=17 * mm, topMargin=16 * mm, bottomMargin=16 * mm, title=request.title, author="JalSetu")
    story = [Paragraph("JALSETU  ·  WATER INTELLIGENCE", styles["JalKicker"]), Paragraph("Evidence Report", styles["JalTitle"]), Paragraph(escape(request.title), styles["JalBody"]), Spacer(1, 10)]
    overview = [[Paragraph("<b>District</b><br/>" + escape(request.region_name), styles["JalBody"]), Paragraph("<b>Observation period</b><br/>" + escape(request.analysis_period), styles["JalBody"]), Paragraph("<b>Report ID</b><br/>" + report_id, styles["JalBody"]), Paragraph("<b>Generated</b><br/>" + now, styles["JalBody"])]]
    table = Table(overview, colWidths=[43 * mm] * 4)
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), PALE), ("BOX", (0, 0), (-1, -1), .5, BORDER), ("INNERGRID", (0, 0), (-1, -1), .5, BORDER), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    story += [table, Spacer(1, 12), Paragraph("Report scope", styles["JalHeading"]), Paragraph(escape(request.geographic_scope), styles["JalBody"])]
    metrics = [_metric(item.evidence_id.replace("_", " ").title(), _format_measurement(item), styles) for item in request.evidence[:3]]
    if metrics:
        story += [Spacer(1, 8), Table([metrics], hAlign="LEFT", style=[("VALIGN", (0, 0), (-1, -1), "TOP")])]
    assessment = request.ai_assessment
    story += [Paragraph("Executive summary", styles["JalHeading"])]
    if assessment:
        mode = "Gemini-assisted assessment" if assessment.mode == "gemini" else "Deterministic fallback assessment"
        story += [Paragraph(mode, styles["JalKicker"]), Paragraph(escape(assessment.executive_summary), styles["JalBody"])]
        if assessment.key_observations:
            story += [Spacer(1, 6), Paragraph("Key findings", styles["JalHeading"])]
            story += [Paragraph("• " + escape(item), styles["JalBody"]) for item in assessment.key_observations]
        if assessment.suggested_follow_up_actions:
            story += [Spacer(1, 6), Paragraph("Investigation recommendations", styles["JalHeading"])]
            story += [Paragraph("• " + escape(item), styles["JalBody"]) for item in assessment.suggested_follow_up_actions]
    else:
        story += [Paragraph("No AI assessment was supplied. This summary is limited to the validated evidence and structured findings below.", styles["JalBody"])]
    story += [Paragraph("Validated cross-source findings", styles["JalHeading"])]
    for finding in request.findings:
        story.append(KeepTogether([Paragraph(escape(finding.title), styles["JalBody"]), Paragraph("Evidence: " + escape(", ".join(finding.evidence_ids)) + "<br/>Limitations: " + escape("; ".join(finding.limitations) or "None supplied."), styles["JalMuted"]), Spacer(1, 7)]))
    story += [Paragraph("Evidence register", styles["JalHeading"])]
    rows = [["Evidence", "Date", "Measurement", "Source identifier"]] + [[item.evidence_id, item.observation_date, _format_measurement(item), item.source_identifier] for item in request.evidence]
    evidence_table = Table(rows, repeatRows=1, colWidths=[34 * mm, 28 * mm, 42 * mm, 68 * mm])
    evidence_table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), TEAL), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), .35, BORDER), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 7.5), ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story += [evidence_table]
    if context:
        rain, water = context.get("rainfall"), context.get("surface_water")
        rain_history = sorted(context.get("rainfall_history", []), key=lambda x: x.observation_date)
        water_history = sorted(context.get("surface_history", []), key=lambda x: x.observation_date)
        story += [Paragraph("Geospatial evidence", styles["JalHeading"]), DistrictMap(context.get("pilot_boundaries", []), request.region_name), Spacer(1, 5), OverlayMap(context.get("overlay"), request.region_name, water) if water else Paragraph("Selected surface-water observation unavailable.", styles["JalMuted"]), Paragraph("Detected water represents water classified in observed satellite pixels. Unobserved pixels are not necessarily dry land, and detected area is not necessarily total surface-water area.", styles["JalMuted"]), Paragraph("Analytical charts", styles["JalHeading"])]
        if rain:
            year = rain.observation_date.year
            distribution = [(x.observation_date.isoformat(), x.value) for x in rain_history if x.observation_date.year == year]
            story += [EvidenceChart(f"Monthly rainfall distribution — {year}", "mm/month", distribution, RAIN, rain.observation_date.isoformat(), bars=True, note="Months without a stored observation are not shown as zero.")]
        story += [Spacer(1, 5), EvidenceChart("Historical rainfall trend", "mm/month", [(x.observation_date.isoformat(), x.value) for x in rain_history], RAIN, rain.observation_date.isoformat() if rain else None, note="Observed monthly precipitation only; no gaps are interpolated."), Spacer(1, 5), EvidenceChart("Historical detected surface-water trend", "km²", [(x.observation_date.isoformat(), x.value) for x in water_history], TEAL, water.observation_date.isoformat() if water else None, note="Observation coverage varies by source metadata; missing observations are not interpolated."), Spacer(1, 5), ScatterChart(context.get("screened", []), context.get("correlation"))]
    story += [Paragraph("Evidence quality and scientific limitations", styles["JalHeading"])]
    limitations = request.quality_limitations + ([*assessment.data_limitations] if assessment else [])
    for limitation in dict.fromkeys(limitations or ["Water-body area, regional rainfall, and groundwater measurements have different spatial supports. Patterns do not establish causation."]):
        story.append(Paragraph("• " + escape(limitation), styles["JalBody"]))
    if context:
        rain, water = context.get("rainfall"), context.get("surface_water")
        story += [Paragraph("Server-validated analytical context", styles["JalHeading"])]
        analytics = []
        if rain: analytics.append(f"Selected rainfall: {rain.value:.2f} {rain.unit}; same-month short reference: {context.get('rain_reference'):.2f} {rain.unit}" if context.get("rain_reference") is not None else f"Selected rainfall: {rain.value:.2f} {rain.unit}; same-month short reference unavailable.")
        if water: analytics.append(f"Selected detected water: {water.value:.2f} {water.unit}; same-month short reference: {context.get('water_reference'):.2f} {water.unit}" if context.get("water_reference") is not None else f"Selected detected water: {water.value:.2f} {water.unit}; same-month short reference unavailable.")
        analytics.append(f"Matched monthly periods: {len(context.get('pairs', []))}; coverage-screened pairs (both ≥95%): {len(context.get('screened', []))}; Pearson correlation: {context.get('correlation'):.3f}" if context.get("correlation") is not None else f"Matched monthly periods: {len(context.get('pairs', []))}; coverage-screened pairs (both ≥95%): {len(context.get('screened', []))}; Pearson correlation unavailable (requires at least 12 nonzero-variance pairs).")
        groundwater = context.get("groundwater", {})
        analytics.append(f"Groundwater availability: {groundwater.get('stations', 0)} telemetry stations; {groundwater.get('wells', 0)} KWRIS directory wells; {groundwater.get('measurements', 0)} validated groundwater measurements. Catalogue records do not establish compatible groundwater trends.")
        story += [Paragraph("• " + escape(item), styles["JalBody"]) for item in analytics]
    story += [Spacer(1, 8), Paragraph("Methodology note", styles["JalHeading"]), Paragraph("JalSetu formats validated submitted observations for review. Short same-month references are not climatological normals. Aggregate detected-water comparisons do not establish permanent physical change or identical satellite footprints.", styles["JalMuted"])]
    document.build(story, onFirstPage=lambda canvas, doc: footer(canvas, doc, report_id), onLaterPages=lambda canvas, doc: footer(canvas, doc, report_id))
    return buffer.getvalue(), report_id


def footer(canvas, doc, report_id: str) -> None:
    canvas.saveState(); canvas.setStrokeColor(BORDER); canvas.line(17 * mm, 12 * mm, A4[0] - 17 * mm, 12 * mm); canvas.setFont("Helvetica", 8); canvas.setFillColor(colors.HexColor("#64748B")); canvas.drawString(17 * mm, 7 * mm, f"JalSetu · {report_id}"); canvas.drawRightString(A4[0] - 17 * mm, 7 * mm, f"Page {doc.page}"); canvas.restoreState()
