def classFactory(iface):
    from .plugin import MapPosterPlugin

    return MapPosterPlugin(iface)
