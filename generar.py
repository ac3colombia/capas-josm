#!/usr/bin/env python3
"""Genera capas_ac3.xml (fuentes de imágenes de JOSM) a partir del GetCapabilities del GeoServer de osm.lat.
Uso: python3 generar.py  -> escribe capas_ac3.xml en esta carpeta. AC3 - capítulo de OpenStreetMap en Colombia."""
import urllib.request, xml.etree.ElementTree as ET, re, html, datetime, os

CAPS = "https://geoserver.osm.lat/geoserver/ows?service=WMS&version=1.3.0&request=GetCapabilities"
BASE = "https://geoserver.osm.lat/geoserver/%s/ows?FORMAT=image/png&TRANSPARENT=TRUE&VERSION=1.3.0&SERVICE=WMS&REQUEST=GetMap&LAYERS=%s&STYLES=&CRS={proj}&WIDTH={width}&HEIGHT={height}&BBOX={bbox}"
UA = "AC3-capas-josm/1.0 (+https://github.com/ac3colombia/capas-josm)"
NS = {"w": "http://www.opengis.net/wms", "x": "http://www.w3.org/1999/xlink"}

# Por workspace: categoría de JOSM, si va encima de otra imagen (overlay) y atribución por defecto.
WS = {
    "FlyNorth": ("photo", False, "Fly North"),
    "indoor_fce": ("historicphoto", False, "Planos de evacuación de la UNAL (Wikimedia Commons)"),
    "osm_notes": ("qa", True, "OSM Notes"),
    "WaterwayMap": ("qa", True, "WaterwayMap.org"),
}
DEF = ("other", True, "")

# Ortoimágenes de IDECA en el proxy de AC3 (MapProxy en ortofotos.ac3.org.co). Bogotá.
ORTO_URL = "https://ortofotos.ac3.org.co/wmts/%s/webmercator/{zoom}/{x}/{y}.jpeg"
ORTO = [  # capa, nombre, categoría, licencia, nota
    ("ideca_2025", "Ortoimagen urbana IDECA 2025", "photo", "CC BY 4.0", "Se puede trazar en OSM. Pon en la fuente: Ortoimagen IDECA 2025 (CC BY 4.0)."),
    ("ideca_2020", "Ortoimagen urbana IDECA 2020 (solo comparar, no trazar)", "historicphoto", "CC BY-NC-SA", "Licencia no comercial: NO se puede trazar en OSM. Solo para comparar."),
    ("ideca_2017", "Ortofoto IDECA 2017", "historicphoto", "CC BY-SA 4.0", "Revisa la página de permisos de Colombia en el wiki de OSM antes de trazar."),
    ("ideca_2014", "Ortofoto IDECA 2014 (solo comparar, no trazar)", "historicphoto", "CC BY-NC", "Licencia no comercial: NO se puede trazar en OSM. Solo para comparar."),
]


# Relieve propio de AC3 (Copernicus DEM GLO-30) en Martin, teselas.ac3.org.co. Toda Colombia. Teselas PNG de 256 px.
RELIEVE_URL = "https://teselas.ac3.org.co/%s/{zoom}/{x}/{y}"
COPERNICUS = ("produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 "
              "provided under COPERNICUS by the European Union and ESA; all rights reserved")
COPERNICUS_URL = "https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM"
RELIEVE = [  # capa, nombre, zoom mínimo, zoom máximo, nota
    ("relieve_sombreado", "Relieve - Sombreado (Copernicus DEM 30 m)", 5, 13,
     "Sombreado transparente para poner encima de la foto."),
    ("relieve_curvas", "Relieve - Curvas de nivel (Copernicus DEM 30 m)", 9, 13,
     "Curvas cada 250 m (z9-10), 100 m (z11), 50 m (z12) y 25 m (z13); las gruesas son las maestras. Calculadas por AC3, suavizadas."),
]
RELIEVE_AVISO = ("Es un modelo de SUPERFICIE: incluye copas de árboles y edificios, no solo el suelo. "
                 "Sirve de referencia para ubicarse; no copies alturas ni curvas a OSM [!] (la licencia exige que quien reciba los datos "
                 "cumpla sus condiciones; falta confirmar que sea compatible con la ODbL). "
                 "The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.")


def zoom_de_escala(esc):  # escala máxima de GeoServer -> zoom mínimo aproximado (tesela de 256 px)
    z = 0
    while 559082264 / (2 ** z) > esc and z < 24: z += 1
    return z


def main():
    req = urllib.request.Request(CAPS, headers={"User-Agent": UA})
    raiz = ET.fromstring(urllib.request.urlopen(req, timeout=120).read())
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<!-- Generado por generar.py el %s desde el GeoServer de osm.lat, el proxy de ortofotos y el relieve de AC3. No editar a mano. -->'
           % datetime.date.today().isoformat(),
           '<imagery xmlns="http://josm.openstreetmap.de/maps-1.0">']
    n = 0
    for l in raiz.findall(".//w:Layer/w:Layer", NS):
        nombre = l.findtext("w:Name", None, NS)
        if not nombre or ":" not in nombre: continue
        ws, capa = nombre.split(":", 1)
        cat, overlay, atr_def = WS.get(ws, DEF)
        titulo = l.findtext("w:Title", nombre, NS)
        titulo = re.sub(r"\s*\(IDECA, CC BY 4\.0(, descargada el [0-9-]+)?\)", "", titulo).strip()
        atr = l.findtext("w:Attribution/w:Title", None, NS) or atr_def
        atr_url = l.find("w:Attribution/w:OnlineResource", NS)
        atr_url = atr_url.get("{http://www.w3.org/1999/xlink}href") if atr_url is not None else ""
        resumen = (l.findtext("w:Abstract", "", NS) or "").strip()
        bb = l.find("w:EX_GeographicBoundingBox", NS)
        esc = l.findtext("w:MaxScaleDenominator", None, NS)
        url = BASE % (urllib.parse.quote(ws), urllib.parse.quote(capa))
        e = ["  <entry overlay=\"true\">" if overlay else "  <entry>",
             "    <name>AC3 · %s</name>" % html.escape(titulo),
             "    <id>ac3-%s</id>" % re.sub(r"[^a-z0-9]+", "-", nombre.lower()).strip("-"),
             "    <type>wms</type>",
             "    <url><![CDATA[%s]]></url>" % url,
             "    <projections><code>EPSG:4326</code><code>EPSG:3857</code><code>EPSG:4686</code></projections>",
             "    <category>%s</category>" % cat,
             "    <country-code>CO</country-code>"]
        if atr: e.append("    <attribution-text mandatory=\"true\">%s</attribution-text>" % html.escape(atr))
        if atr_url: e.append("    <attribution-url>%s</attribution-url>" % html.escape(atr_url))
        if resumen: e.append("    <description lang=\"es\">%s</description>" % html.escape(resumen[:400]))
        if esc: e.append("    <min-zoom>%d</min-zoom>" % zoom_de_escala(float(esc)))
        if bb is not None:
            v = {k: float(bb.findtext("w:" + k, "0", NS)) for k in
                 ("westBoundLongitude", "eastBoundLongitude", "southBoundLatitude", "northBoundLatitude")}
            if not (-180 <= v["westBoundLongitude"] <= 180 and -90 <= v["southBoundLatitude"] <= 90
                    and -180 <= v["eastBoundLongitude"] <= 180 and -90 <= v["northBoundLatitude"] <= 90):
                print("aviso: caja lat/lon mala en GeoServer, se omite:", nombre)
            else:
              e.append('    <bounds min-lat="%.5f" min-lon="%.5f" max-lat="%.5f" max-lon="%.5f"/>' % (
                  v["southBoundLatitude"], v["westBoundLongitude"], v["northBoundLatitude"], v["eastBoundLongitude"]))
        e.append("  </entry>")
        out += e; n += 1
    for capa, nom, cat, lic, nota in ORTO:
        out += ["  <entry>",
                "    <name>AC3 · %s</name>" % html.escape(nom),
                "    <id>ac3-ortofotos-%s</id>" % capa.replace("_", "-"),
                "    <type>tms</type>",
                "    <url><![CDATA[%s]]></url>" % (ORTO_URL % capa),
                "    <category>%s</category>" % cat,
                "    <country-code>CO</country-code>",
                "    <attribution-text mandatory=\"true\">IDECA - Infraestructura de Datos Espaciales de Bogotá (%s)</attribution-text>" % html.escape(lic),
                "    <attribution-url>https://www.ideca.gov.co/</attribution-url>",
                "    <description lang=\"es\">%s Copia en caché de AC3; contacto@ac3.org.co.</description>" % html.escape(nota),
                "    <max-zoom>22</max-zoom>",
                '    <bounds min-lat="3.72000" min-lon="-74.45000" max-lat="4.84000" max-lon="-73.98000"/>',
                "  </entry>"]
        n += 1
    for capa, nom, zmin, zmax, nota in RELIEVE:
        out += ["  <entry overlay=\"true\">",
                "    <name>AC3 · %s</name>" % html.escape(nom),
                "    <id>ac3-%s</id>" % capa.replace("_", "-"),
                "    <type>tms</type>",
                "    <url><![CDATA[%s]]></url>" % (RELIEVE_URL % capa),
                "    <category>elevation</category>",
                "    <country-code>CO</country-code>",
                "    <attribution-text mandatory=\"true\">%s</attribution-text>" % html.escape(COPERNICUS),
                "    <attribution-url>%s</attribution-url>" % COPERNICUS_URL,
                "    <description lang=\"es\">%s</description>" % html.escape(nota + " " + RELIEVE_AVISO),
                "    <min-zoom>%d</min-zoom>" % zmin,
                "    <max-zoom>%d</max-zoom>" % zmax,
                '    <bounds min-lat="-4.30000" min-lon="-82.00000" max-lat="16.50000" max-lon="-66.80000"/>',
                "  </entry>"]
        n += 1
    out.append("</imagery>")
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "capas_ac3.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print("capas:", n)


if __name__ == "__main__":
    import urllib.parse
    main()
