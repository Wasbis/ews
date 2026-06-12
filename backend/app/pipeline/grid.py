from geoalchemy2.shape import to_shape
from shapely.geometry import Point

PIXEL_DEG = 0.07  # ~7.5km, approximates TROPOMI pixel size


def aoi_grid_points(site) -> list[tuple[float, float]]:
    """Generate a regular lat/lon grid covering the site's AOI bounding box."""
    polygon = to_shape(site.aoi_polygon)
    minx, miny, maxx, maxy = polygon.bounds

    points: list[tuple[float, float]] = []
    lat = miny
    while lat <= maxy:
        lon = minx
        while lon <= maxx:
            pixel = Point(lon, lat).buffer(PIXEL_DEG / 2)
            if polygon.intersects(pixel):
                points.append((round(lat, 5), round(lon, 5)))
            lon += PIXEL_DEG
        lat += PIXEL_DEG

    if not points:
        center = polygon.centroid
        points.append((round(center.y, 5), round(center.x, 5)))

    return points
