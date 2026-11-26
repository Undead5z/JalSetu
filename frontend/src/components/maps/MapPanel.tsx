import { Layers3, Minus, Plus } from 'lucide-react'
import type { MouseEventHandler, ReactNode } from 'react'
import { IconButton } from '../ui/Button'

type MapPanelProps = { children?: ReactNode; label?: string; onZoomIn?: MouseEventHandler<HTMLButtonElement>; onZoomOut?: MouseEventHandler<HTMLButtonElement>; onLayers?: MouseEventHandler<HTMLButtonElement> }

/** Styled host for a future React-Leaflet map. It intentionally renders no locations. */
export function MapPanel({ children, label = 'Map workspace', onZoomIn, onZoomOut, onLayers }: MapPanelProps) {
  return <section className="js-map-panel" aria-label={label}><div className="js-map-panel__grid" aria-hidden="true"/><div className="js-map-panel__controls"><IconButton label="Zoom in" onClick={onZoomIn} disabled={!onZoomIn}><Plus size={17}/></IconButton><IconButton label="Zoom out" onClick={onZoomOut} disabled={!onZoomOut}><Minus size={17}/></IconButton><IconButton label="Choose map layers" onClick={onLayers} disabled={!onLayers}><Layers3 size={17}/></IconButton></div><div className="js-map-panel__content">{children}</div><p className="js-map-panel__attribution">Map data will be shown after validated geographic records are imported.</p></section>
}
