// APOKET | Farmácias e academias, município de São Paulo + margem de 5 km
// Caixa (S,W,N,E) calculada a partir da malha IBGE (CD_MUN 3550308), EPSG:4326.
// Data fixa: a mesma consulta, rodada de novo, deve devolver o mesmo conjunto.
// Fonte: © colaboradores do OpenStreetMap, licença ODbL.
[out:json][timeout:180][date:"2026-11-12T00:00:00Z"][bbox:-24.0582,-46.8844,-23.3075,-46.3142];
(
  nwr["amenity"="pharmacy"];
  nwr["leisure"="fitness_centre"];
);
out center tags;
