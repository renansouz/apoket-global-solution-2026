import React, { useEffect, useMemo } from 'react';
import L from 'leaflet';
import { CircleMarker, GeoJSON, MapContainer, Popup, TileLayer, useMap } from 'react-leaflet';
import { formatNumber } from '../data/adapter.js';

const DEFAULT_CENTER=[-23.55,-46.58];
const distanceKey = category => category==='pharmacy' ? 'pharmacy_nearest_m_ov75' : 'gym_nearest_m_ov75';
const categoryName = category => category==='pharmacy' ? 'Farmácia' : 'Academia';
function accessColor(distance) {
  if(!Number.isFinite(distance))return '#9eabb0';
  if(distance<=500)return '#10a988';
  if(distance<=1000)return '#dea345';
  return '#cf665a';
}
function FocusMap({ points, sectors, mode, districtId, boundaries }) {
  const map=useMap();
  const refKey=useMemo(()=>JSON.stringify({mode,districtId,points:points.map(p=>p.id), boundaries:boundaries?.features.map(f=>f.properties.district_code)}),[mode,districtId,points,boundaries]);
  useEffect(()=>{
    const handler=setTimeout(()=>{
      map.invalidateSize();
      const targetFeatures=boundaries?.features.filter(f=>districtId==='all'||f.properties.district_code===districtId)||[];
      if(targetFeatures.length) {
        try {
          const b=L.geoJSON({type:'FeatureCollection',features:targetFeatures}).getBounds();
          if(b.isValid()) {map.fitBounds(b,{padding:[24,24],maxZoom:14});return;}
        } catch (_) { /* fallback to measured coordinates */ }
      }
      const coords=(mode==='access'?sectors:points)
        .filter(p=>Number.isFinite(p.lat) && Number.isFinite(p.lon)).map(p=>[p.lat,p.lon]);
      if(coords.length===1)map.setView(coords[0],13);
      else if(coords.length>1)map.fitBounds(coords,{padding:[24,24],maxZoom:13});
      else map.setView(DEFAULT_CENTER,11);
    },80);
    return ()=>clearTimeout(handler);
  },[map,refKey]);
  return null;
}

export default function TerritoryMap({points,sectors,mode,showPointsInAccess,category,districtId,boundaries,boundaryVersion,onSelectDistrict}) {
  const showPois=mode==='establishments'||showPointsInAccess;
  return <div className="map-frame" aria-label="Mapa interativo de estabelecimentos e setores censitários">
    <MapContainer center={DEFAULT_CENTER} zoom={11} scrollWheelZoom={false} style={{width:'100%',height:'100%'}}>
      <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'/>
      <FocusMap points={points} sectors={sectors} mode={mode} districtId={districtId} boundaries={boundaries}/>
      {boundaries && <GeoJSON key={`${districtId}-${boundaryVersion}`} data={boundaries}
        style={f=>({color:f.properties.district_code===districtId?'#006f74':'#477f87',weight:f.properties.district_code===districtId?3:1.7,opacity:.85,fillColor:'#1b9e91',fillOpacity:f.properties.district_code===districtId ? 0.055 : 0.025})}
        onEachFeature={(f,layer)=>{
          layer.bindTooltip(f.properties.district_name,{sticky:true});
          layer.on('click',()=>onSelectDistrict(f.properties.district_code));
        }}/>
      }
      {mode==='access' && sectors.filter(s=>Number.isFinite(s.lat)&&Number.isFinite(s.lon)).map(s=>{
        const dist=s[distanceKey(category)];const color=accessColor(dist);
        return <CircleMarker key={s.sector_code} center={[s.lat,s.lon]} radius={4.2} pathOptions={{color,fillColor:color,fillOpacity:.74,weight:1}}>
          <Popup><strong>Setor {s.sector_code}</strong><br/>População: {formatNumber(s.population)}<br/>{categoryName(category)} mais próxima (Overture ≥ 0,75): {Number.isFinite(dist)?`${formatNumber(dist)} m (linha reta)`:'Sem dados'}<br/><small>Ponto representativo, não perímetro do setor.</small></Popup>
        </CircleMarker>;
      })}
      {showPois && points.filter(p=>Number.isFinite(p.lat)&&Number.isFinite(p.lon)).map(p=>{
        const osm=p.source==='osm';
        return <CircleMarker key={p.id} center={[p.lat,p.lon]} radius={osm?6:4.5} pathOptions={{color:osm?'#187db4':'#087766',fillColor:osm?'#34adf5':'#22c5a3',fillOpacity:.83,weight:1}}>
          <Popup><strong>{p.name||'Nome não informado'}</strong><br/>{categoryName(p.category)}<br/>Fonte: {osm?'OpenStreetMap':'Overture Maps'}{p.confidence!==null&&<><br/>Confiança: {formatNumber(p.confidence,2)}</>}<br/><small>Registro mapeado, operação atual não verificada.</small></Popup>
        </CircleMarker>;
      })}
    </MapContainer>
    <div className="map-overlay"><span className="map-overlay-dot"/>{mode==='access'?'Acesso por setor · Overture ≥ 0,75': 'Estabelecimentos filtrados'} · {districtId==='all'?'3 distritos da amostra': '1 distrito selecionado'}</div>
  </div>;
}
