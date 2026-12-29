from pathlib import Path

from qgis.core import (
    QgsDataSourceUri,
    QgsFillSymbol,
    QgsGradientFillSymbolLayer,
    QgsLayerTreeLayer,
    QgsLayoutItemLabel,
    QgsLayoutItemShape,
    QgsLayoutPoint,
    QgsLayoutSize,
    QgsMapLayer,
    QgsPrintLayout,
    QgsReadWriteContext,
    QgsRectangle,
    QgsVectorTileLayer,
)
from qgis.PyQt.QtCore import QByteArray
from qgis.PyQt.QtGui import QColor, QFont, QFontMetricsF
from qgis.PyQt.QtXml import QDomDocument


ASSETS = Path(__file__).with_name("assets")
TILE_URL = "https://tiles.openfreemap.org/planet/latest/{z}/{x}/{y}.pbf"
THEME_PROPERTY = "map_poster_template/theme"
ACCENTS = {"Gold": "#d5b570", "Green": "#037971"}
ATTRIBUTION = "© OpenStreetMap contributors · OpenMapTiles · OpenFreeMap"


def load_basemap(project, theme):
    for layer in project.mapLayers().values():
        if isinstance(layer, QgsVectorTileLayer) and layer.isValid():
            if layer.customProperty(THEME_PROPERTY) == theme:
                return layer, False

    uri = QgsDataSourceUri()
    uri.setParam("type", "xyz")
    uri.setParam("url", TILE_URL)
    uri.setParam("zmin", "0")
    uri.setParam("zmax", "14")
    layer = QgsVectorTileLayer(
        bytes(uri.encodedUri()).decode(), f"OpenFreeMap · {theme}"
    )
    if not layer.isValid():
        raise RuntimeError(
            "The OpenFreeMap vector tile layer could not be initialized."
        )
    message, loaded = layer.loadNamedStyle(
        str(ASSETS / f"OFM-{theme}.qml"), QgsMapLayer.StyleCategory.Symbology
    )
    if not loaded:
        raise RuntimeError(f"The {theme} style could not be loaded. {message}")
    layer.setCustomProperty(THEME_PROPERTY, theme)
    return layer, True


def set_text(label, text, color=None):
    if "[%" in text:
        raise ValueError("Poster text cannot include the QGIS expression opener [%.")

    label.setText(text)
    if not text:
        return
    text_format = label.textFormat()
    font = QFont(text_format.font())
    point_size = text_format.size()
    font.setPixelSize(1000)
    # Print units are millimeters. Measure at high resolution to ignore screen DPI.
    width = QFontMetricsF(font).horizontalAdvance(text)
    available_pt = max(label.sizeWithUnits().width() - 3, 1) * 72 / 25.4
    if width:
        text_format.setSize(min(point_size, 1000 * available_pt / width))
    if color:
        text_format.setColor(QColor(color))
    label.setTextFormat(text_format)


def replace_fade(layout):
    original = layout.itemById("poster_fade")
    fade = QgsLayoutItemShape(layout)
    fade.setId("poster_fade")
    fade.setShapeType(QgsLayoutItemShape.Shape.Rectangle)
    symbol = QgsFillSymbol()
    symbol.changeSymbolLayer(0, QgsGradientFillSymbolLayer.create({
        "color": "255,255,255,0",
        "gradient_color2": "255,255,255,245",
        "reference_point1": "0.5,0",
        "reference_point2": "0.5,1",
    }))
    fade.setSymbol(symbol)
    layout.addLayoutItem(fade)
    fade.attemptMove(original.positionWithUnits())
    fade.attemptResize(original.sizeWithUnits())
    layout.removeLayoutItem(original)
    layout.moveItemToBottom(fade)
    layout.raiseItem(fade)


def coordinates_expression(map_id, x_fraction=0.5, y_fraction=0.5):
    return (
        "[% with_variable('poster_map', item_variables('" + map_id + "'), "
        "with_variable('bounds', map_get(@poster_map, 'map_extent'), "
        "with_variable('center', transform(make_point("
        f"x_min(@bounds) + (x_max(@bounds) - x_min(@bounds)) * {x_fraction:.12f}, "
        f"y_max(@bounds) - (y_max(@bounds) - y_min(@bounds)) * {y_fraction:.12f}"
        "), map_get(@poster_map, 'map_crs'), 'EPSG:4326'), "
        "format_number(abs(y(@center)), 4) || '° ' || "
        "if(y(@center) < 0, 'S', 'N') || '  ·  ' || "
        "format_number(abs(x(@center)), 4) || '° ' || "
        "if(x(@center) < 0, 'W', 'E')))) %]"
    )


def create_poster(
    *, project, extent, crs, visible_layers, title, subtitle,
    paper, design, theme, show_coordinates,
):
    if not crs.isValid() or not extent.isFinite() or extent.isEmpty():
        raise ValueError("Zoom to the area you want to print in the QGIS map canvas.")
    if not theme and not visible_layers:
        raise ValueError("Turn on a map layer or choose an OpenFreeMap style.")

    document = QDomDocument()
    data = (ASSETS / f"{design}_{paper}.qpt").read_bytes()
    parsed = document.setContent(QByteArray(data))
    valid = parsed[0] if isinstance(parsed, tuple) else bool(parsed)
    if not valid:
        raise RuntimeError("QGIS could not read the poster template.")
    layout = QgsPrintLayout(project)
    _, loaded = layout.loadFromTemplate(document, QgsReadWriteContext())
    if not loaded:
        raise RuntimeError("QGIS could not create the poster layout.")

    map_id = "Map Circle" if design == "circle" else "main_map"
    map_item = layout.itemById(map_id)
    maps = [map_item]
    map_extent = QgsRectangle(extent)
    x_fraction = y_fraction = 0.5
    if design == "circle":
        maps.append(layout.itemById("Map Base"))
        frame = layout.itemById("circle_frame")
        # Center the canvas on the circular opening instead of the sheet.
        rect = map_item.rect()
        center = frame.sceneBoundingRect().center() - map_item.scenePos()
        x_fraction, y_fraction = center.x() / rect.width(), center.y() / rect.height()
        units = max(extent.width() / rect.width(), extent.height() / rect.height())
        dx = (0.5 - x_fraction) * rect.width() * units
        dy = (y_fraction - 0.5) * rect.height() * units
        map_extent = QgsRectangle(
            extent.xMinimum() + dx, extent.yMinimum() + dy,
            extent.xMaximum() + dx, extent.yMaximum() + dy,
        )
        map_item.itemClippingSettings().setSourceItem(frame)
        map_item.itemClippingSettings().setEnabled(True)
    else:
        replace_fade(layout)
        layout.removeLayoutItem(layout.itemById("instructions"))
        set_text(layout.itemById("secondary_location"), subtitle)

    accent = ACCENTS.get(theme) if design == "circle" else None
    set_text(layout.itemById("city_title"), title, accent)
    coordinates = layout.itemById("map_center_coordinates")
    coordinates.setText(
        coordinates_expression(map_id, x_fraction, y_fraction)
        if show_coordinates else ""
    )
    if accent:
        coordinates_format = coordinates.textFormat()
        coordinates_format.setColor(QColor(accent))
        coordinates.setTextFormat(coordinates_format)

    new_basemap = False
    if theme:
        basemap, new_basemap = load_basemap(project, theme)
        layers = [basemap]
        add_attribution(layout, coordinates)
    else:
        layers = visible_layers

    for item in maps:
        item.setCrs(crs)
        item.setLayers(layers)
        item.setKeepLayerSet(True)
        item.setDrawAnnotations(False)
        item.zoomToExtent(map_extent)
    layout.setReferenceMap(map_item)

    manager = project.layoutManager()
    base_name = f"{title} · {paper}"
    name = base_name
    number = 2
    while manager.layoutByName(name):
        name = f"{base_name} ({number})"
        number += 1
    layout.setName(name)

    if new_basemap:
        project.addMapLayer(basemap, False)
        node = QgsLayerTreeLayer(basemap)
        node.setItemVisibilityChecked(False)
        project.layerTreeRoot().addChildNode(node)
    if not manager.addLayout(layout):
        if new_basemap:
            project.removeMapLayer(basemap.id())
        raise RuntimeError("The poster could not be added to the project.")
    return layout


def add_attribution(layout, coordinates):
    page = layout.pageCollection().page(0).pageSize()
    label = QgsLayoutItemLabel(layout)
    label.setId("basemap_attribution")
    label.setText(ATTRIBUTION)
    label.setHAlign(coordinates.hAlign())
    label.setVAlign(coordinates.vAlign())
    text_format = label.textFormat()
    text_format.setSize(7)
    text_format.setColor(QColor("#474747"))
    label.setTextFormat(text_format)
    layout.addLayoutItem(label)
    label.attemptMove(QgsLayoutPoint(0, page.height() - 6))
    label.attemptResize(QgsLayoutSize(page.width(), 5))
