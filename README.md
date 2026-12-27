# Capas de AC3 para JOSM

Lista de **fuentes de imágenes de JOSM** con las capas del GeoServer de osm.lat que usa AC3 (capítulo de OpenStreetMap en Colombia): IDECA, IGAC, DANE, Acueducto de Bogotá, Jardín Botánico, siluetas de edificios de Microsoft y Google, ortofotos de Fly North, notas de OSM, WaterwayMap y planos de la FCE de la UNAL.

Ventaja frente a copiar `preferences_imagery.xml` a mano: cada mapeador agrega **una sola vez** la dirección de la lista y JOSM la mantiene al día. Cuando se agregue o cambie una capa, aparece sola.

## Cómo agregarla en JOSM

1. **Editar → Preferencias** (F12) → pestaña **Imágenes** (el ícono del globo).
2. Abajo, en **Fuentes de imágenes**, botón **+** y pega:

   `https://raw.githubusercontent.com/ac3colombia/capas-josm/main/capas_ac3.xml`

3. Aceptar y reiniciar JOSM.
4. Las capas aparecen en el menú **Imágenes**, con nombres que empiezan por «AC3 ·» (las de Colombia, dentro del submenú del país).

Las capas vectoriales van como capas **superpuestas** (transparentes, encima de la foto). Las siluetas de edificios, Construcción y Placas solo se dibujan de cerca.

## Atribución y uso

Cada capa lleva su atribución (IDECA CC BY 4.0, IGAC, DANE, EAAB, JBB, Microsoft ODbL, Google CC BY 4.0 / ODbL, Fly North…). Son **referencias para mapear**: no se importan datos a OSM sin revisar ni sin seguir las [pautas de importación](https://wiki.openstreetmap.org/wiki/Import/Guidelines).

## Cómo se regenera

`capas_ac3.xml` **no se edita a mano**: lo genera `generar.py` leyendo el GetCapabilities del GeoServer.

```
python3 generar.py
```

Validado contra el esquema `maps.xsd` de JOSM.
