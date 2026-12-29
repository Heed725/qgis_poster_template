# Map Poster Template 1.0.0

Create editable 300 dpi portrait print layouts based on the supplied QGIS Map Poster Template archive.

[![Build and audit](https://github.com/Heed725/qgis_poster_template/actions/workflows/plugin.yml/badge.svg)](https://github.com/Heed725/qgis_poster_template/actions/workflows/plugin.yml)

## Install

1. Download [map_poster_template-1.0.0.zip](https://github.com/Heed725/qgis_poster_template/raw/refs/heads/main/dist/map_poster_template-1.0.0.zip).
2. Open QGIS and go to **Plugins → Manage and Install Plugins → Install from ZIP**.
3. Select the plugin ZIP and click **Install Plugin**.
4. Open **Plugins → Map Poster Template → Create Map Poster…** or use its toolbar icon.

## Create a poster

1. Pan and zoom the QGIS map canvas to the area you want to print.
2. Enter a title and select A2 or A3. The full-page design also accepts a subtitle.
3. Choose visible map layers or use the supplied Gold or Green OpenFreeMap style. OpenFreeMap requires an internet connection.
4. Click **Create Layout**. Edit the map and labels in the Layout Designer and use its PDF or image export controls. Save the QGIS project to retain the layout.

The poster starts from the canvas extent and expands it as needed to fit the page aspect ratio. Reposition or zoom the layout map to adjust the composition. For the circular design, select both map items when changing shared settings. Coordinates are calculated from the primary map, using the center of the circular opening for the circular design. Basemaps are added as hidden project layers so they remain available to layouts. You can turn them on from the Layers panel.

## Compatibility and credits

Tested with QGIS 3.40.6. The code uses QGIS Qt imports and scoped enums for Qt 5 and Qt 6. QGIS 4 runtime verification is pending.

The layouts and color styles come from the supplied template archive. The archive contained no separate license file. The online basemap uses OpenFreeMap, OpenMapTiles and OpenStreetMap data. The plugin adds their attribution when its basemap is selected.

## Support

Report issues in the [GitHub issue tracker](https://github.com/Heed725/qgis_poster_template/issues).

## Changes

1.0.0: Package the supplied A2 and A3 designs and Gold and Green styles as an editable QGIS poster workflow.
