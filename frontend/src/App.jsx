import React, { useEffect, useMemo, useState } from 'react';
import {
  ArrowRight, BarChart3, BrainCircuit, Building2, CheckCircle2, ChevronDown,
  CircleHelp, Compass, Database, Eye, Home, Info, Layers3, MapPinned,
  Menu, MessageCircle, Navigation, Search, Send, ShieldCheck,
  Sparkles, Store, TrendingUp, Users, X,
} from 'lucide-react';
import { BarChart, Bar, ResponsiveContainer, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';
import { categories, demoDistricts, demoPoints, demoSectors, demoMetadata, measures, formatNumber } from './data/adapter.js';
import TerritoryMap from './components/TerritoryMap.jsx';
import { normalizeDistrictGeoJSON } from './data/geojson.js';
import { LupaDock, LupaPage } from './components/LupaChat.jsx';
import { useLupaChat } from './hooks/useLupaChat.js';
import { submitResidentNeed, getResidentSummary, clearLocalResidentNeeds, feedbackApiUrl } from './services/feedback.js';

const pages = [
  { id: 'inicio', label: 'Visão geral', icon: Home },
  { id: 'explorar', label: 'Explorar territórios', icon: MapPinned },
  { id: 'comparar', label: 'Comparar regiões', icon: BarChart3 },
  { id: 'morador', label: 'Espaço do morador', icon: Users },
  { id: 'lupa', label: 'Conversar com Lupa', icon: MessageCircle },
];
const DISTRICTS = demoDistricts.map(d => ({ id: d.district_code, name: d.district_name }));

function Label({ children, subtle = false }) { return <span className={subtle ? 'eyebrow muted' : 'eyebrow'}>{children}</span>; }
function Tag({ children, kind = 'quiet' }) { return <span className={`tag ${kind}`}>{children}</span>; }
function EmptyState({ title, text, children }) { return <div className="empty"><CircleHelp size={29}/><h3>{title}</h3><p>{text}</p>{children}</div>; }
function InfoStrip({children}) {return <div className="info-strip"><Info size={17}/><span>{children}</span></div>;}

function Card({ title, sub, children, action, className = '' }) {
  return <section className={`panel ${className}`}>
    {(title || action) && <div className="panel-head"><div><h3>{title}</h3>{sub && <p>{sub}</p>}</div>{action}</div>}
    {children}
  </section>;
}
function Metric({ icon: Icon, label, value, meta, tone = '' }) {
  return <div className={`metric ${tone}`}><div className="metric-top"><span>{label}</span><Icon size={18}/></div>
    <div className="metric-value">{value}</div><div className="metric-meta">{meta}</div></div>;
}
function Header({ page, onMenu }) {
  const pageData = pages.find(p => p.id === page);
  return <header className="topbar">
    <button className="mobile-menu icon-button" onClick={onMenu} aria-label="Abrir menu"><Menu size={20}/></button>
    <div className="breadcrumb">PLATAFORMA <span>/</span> <strong>{pageData?.label}</strong></div>
    <div className="header-meta"><span className="live-dot"/> Modo amostra <span className="header-divider"/> FIAP · Global Solution 2026.2</div>
  </header>;
}
function Sidebar({ page, setPage, open, close }) {
  return <>
    {open && <button className="scrim" onClick={close} aria-label="Fechar menu"/>}
    <aside className={`sidebar ${open ? 'open' : ''}`}>
      <div className="brand"><div className="brand-icon"><Compass size={24}/></div><div><strong>APOKET<span>.</span></strong><small>INTELIGÊNCIA TERRITORIAL</small></div></div>
      <div className="nav-title">PLATAFORMA</div>
      <nav className="nav">
        {pages.map(({id,label,icon:Icon}) => <button key={id} className={`nav-item ${page===id?'active':''}`} onClick={()=>{setPage(id);close();}}>
          <Icon size={18}/><span>{label}</span>{page===id && <i/>}
        </button>)}
      </nav>
      <div className="sidebar-spacer"/>
      <div className="sidebar-note"><div className="sidebar-note-icon"><ShieldCheck size={17}/></div>
        <strong>Decida com evidências</strong><p>Os dados ajudam a investigar territórios. Não garantem o sucesso de um negócio.</p></div>
      <div className="sidebar-bottom">APOKET <span>•</span> PROJETO ACADÊMICO</div>
    </aside>
  </>;
}
function Hero({ setPage }) {
 return <div className="hero">
    <div className="hero-content"><div className="hero-kicker"><Sparkles size={14}/> INTELIGÊNCIA TERRITORIAL A SEU ALCANCE</div>
      <h1>Uma cidade de possibilidades.<br/><em>Descubra onde explorar.</em></h1>
      <p>Compare distritos, conheça a oferta de serviços e tome decisões com mais informação — sem perder de vista as necessidades das pessoas.</p>
      <button className="button light" onClick={()=>setPage('explorar')}>Explorar territórios <ArrowRight size={17}/></button>
    </div>
    <div className="hero-art" aria-hidden="true"><div className="orbit o1"/><div className="orbit o2"/><div className="orbit o3"/><MapPinned size={80}/><span className="orbit-label l1">MO</span><span className="orbit-label l2">IT</span><span className="orbit-label l3">TA</span></div>
 </div>
}
function Controls({ districtId, setDistrictId, category, setCategory, includeAll = false }) {
  return <div className="filters">
    <label>Região de análise
      <span className="select-wrap"><MapPinned size={16}/><select value={districtId} onChange={e=>setDistrictId(e.target.value)}>
        {includeAll && <option value="all">Todos os distritos da amostra</option>}
        {DISTRICTS.map(d => <option key={d.id} value={d.id}>{d.name}</option>)}
      </select><ChevronDown size={15}/></span>
    </label>
    <label>Categoria comercial
      <span className="select-wrap"><Store size={16}/><select value={category} onChange={e=>setCategory(e.target.value)}>
        {categories.map(c => <option key={c.id} value={c.id}>{c.label}</option>)}
      </select><ChevronDown size={15}/></span>
    </label>
  </div>;
}
function Dashboard({ district, category, setPage, setDistrictId, setCategory }) {
  const m = measures(district, category);
  const label = categories.find(c=>c.id===category).label.toLowerCase();
  const comparison = [...demoDistricts].sort((a,b)=>measures(a, category).overturePer10k - measures(b, category).overturePer10k);
  return <div className="content-stack">
    <Hero setPage={setPage}/>
    <div className="section-title"><div><Label>PANORAMA</Label><h2>Território em foco</h2><p>Indicadores disponíveis na amostra do projeto.</p></div>
      <Controls districtId={district.district_code} setDistrictId={setDistrictId} category={category} setCategory={setCategory}/>
    </div>
    <div className="metrics-grid">
      <Metric icon={Users} label={`População de ${district.district_name}`} value={formatNumber(district.population)} meta="IBGE · Censo 2022"/>
      <Metric icon={Building2} label={`${categories.find(c=>c.id===category).label} mapeadas`} value={formatNumber(m.overtureHighConfidence)} meta="Overture · confiança ≥ 0,75" tone="tint"/>
      <Metric icon={BarChart3} label="Por 10 mil habitantes" value={formatNumber(m.overturePer10k, 2)} meta="Oferta mapeada por população"/>
      <Metric icon={Layers3} label="Registros OpenStreetMap" value={formatNumber(m.osmCount)} meta="Fonte separada · não somar"/>
    </div>
    <div className="columns two-thirds">
      <Card title="Comparação de oferta" sub={`Quantidade de ${label} mapeadas por 10 mil habitantes · Overture ≥ 0,75`} action={<button className="link-button" onClick={()=>setPage('comparar')}>Análise completa <ArrowRight size={15}/></button>}>
        <div className="mini-list">{comparison.map(d=>{
          const value=measures(d,category).overturePer10k;
          const max=Math.max(...comparison.map(x=>measures(x,category).overturePer10k),1);
          return <div className="mini-line" key={d.district_code}>
            <span>{d.district_name}</span><div className="track"><div className={`bar-fill ${d.district_code===district.district_code?'selected':''}`} style={{width:`${100*value/max}%`}}/></div><strong>{formatNumber(value,2)}</strong>
          </div>;
        })}</div>
        <InfoStrip>Menor oferta mapeada por habitante não significa, isoladamente, maior oportunidade ou demanda comercial.</InfoStrip>
      </Card>
      <Card title="O que esta análise mostra?" sub="Transparência e fontes">
        <div className="insight-rows"><div><Database size={18}/><span>População oficial e oferta comercial mapeada</span></div>
          <div><Eye size={18}/><span>Comparação descritiva — não é previsão de faturamento</span></div>
          <div><ShieldCheck size={18}/><span>Fontes mantidas separadas para evitar dupla contagem</span></div></div>
        <button className="button outline full" onClick={()=>setPage('explorar')}>Visualizar no mapa <ArrowRight size={16}/></button>
      </Card>
    </div>
    <div className="cta-strip"><div><span className="cta-icon"><BrainCircuit size={24}/></span><div><strong>Conheça a Lupa</strong><p>Entenda indicadores e descubra os limites dos dados disponíveis.</p></div></div><button className="button dark" onClick={()=>setPage('lupa')}>Abrir assistente <ArrowRight size={16}/></button></div>
  </div>;
}
// T03: os pontos e a camada de acesso usam exclusivamente a amostra versionada do Renan.
const distanceKey = (category) => category === 'pharmacy' ? 'pharmacy_nearest_m_ov75' : 'gym_nearest_m_ov75';
const DISTRICT_GEOJSON_PATH = '/data/districts.geojson';

function accessSummary(sectors, category) {
  const valid = sectors.filter(s => Number.isFinite(s[distanceKey(category)]) && Number.isFinite(s.population) && s.population >= 0);
  const totalPop = valid.reduce((sum,s)=>sum+s.population,0);
  const nearPop = valid.filter(s=>s[distanceKey(category)]<=1000).reduce((sum,s)=>sum+s.population,0);
  const dists = valid.map(s=>s[distanceKey(category)]).sort((a,b)=>a-b);
  const middle=Math.floor(dists.length/2);
  const median = dists.length ? (dists.length%2 ? dists[middle] : (dists[middle-1]+dists[middle])/2) : null;
  return {validSectors:valid.length, medianDistance:median, approxPopulationNear1km:totalPop>0?100*nearPop/totalPop:null};
}

function Explorer({ districtId, setDistrictId, category, setCategory }) {
  const [source,setSource]=useState('all');
  const [minimumConfidence,setMinimumConfidence]=useState('0.75');
  const [mode,setMode]=useState('establishments');
  const [searchText,setSearchText]=useState('');
  const [showPointsInAccess,setShowPointsInAccess]=useState(false);
  const [boundaries,setBoundaries]=useState(null);
  const [boundaryVersion,setBoundaryVersion]=useState(0);
  const [boundaryNotice,setBoundaryNotice]=useState('');
  const [boundaryError,setBoundaryError]=useState('');
  const district=demoDistricts.find(d=>d.district_code===districtId);
  const points=useMemo(()=>demoPoints.filter(p=>
    (districtId==='all'||p.district_code===districtId) &&
    p.category===category &&
    (source==='all'||p.source===source) &&
    (p.source !== 'overture' || minimumConfidence==='all' || (p.confidence!==null && p.confidence>=Number(minimumConfidence))) &&
    (p.name||'').toLocaleLowerCase('pt-BR').includes(searchText.trim().toLocaleLowerCase('pt-BR'))
  ),[districtId,category,source,minimumConfidence,searchText]);
  const sectors=useMemo(()=>demoSectors.filter(s=>districtId==='all'||s.district_code===districtId),[districtId]);
  const m=district?measures(district,category):null;
  const summary=useMemo(()=>accessSummary(sectors,category),[sectors,category]);
  const districtsWithGeometry=boundaries?.features.length||0;

  // Importação local opcional: sem arquivo não afirmamos ter limites oficiais.
  useEffect(()=>{
    const controller=new AbortController();
    fetch(DISTRICT_GEOJSON_PATH,{signal:controller.signal})
      .then(async response => {
        if (!response.ok || !(response.headers.get('content-type')||'').includes('json')) return null;
        return normalizeDistrictGeoJSON(await response.json(),demoDistricts);
      })
      .then(parsed=>{if(parsed){setBoundaries(parsed);setBoundaryVersion(v=>v+1);setBoundaryNotice(`Limites carregados do projeto (${parsed.features.length} distritos).`);}})
      .catch(error=>{if(error.name!=='AbortError') setBoundaryError(`GeoJSON no projeto inválido: ${error.message}`);});
    return ()=>controller.abort();
  },[]);

  async function uploadBoundaries(event) {
    const file=event.target.files?.[0];
    event.target.value='';
    if(!file)return;
    setBoundaryError('');
    try {
      if(file.size>15*1024*1024) throw new Error('O arquivo tem mais de 15 MB; simplifique as geometrias antes.');
      const parsed=normalizeDistrictGeoJSON(JSON.parse(await file.text()), demoDistricts);
      setBoundaries(parsed);
      setBoundaryVersion(v=>v+1);
      setBoundaryNotice(`${parsed.features.length} distritos carregados do arquivo ${file.name} nesta sessão.`);
    } catch(error) {setBoundaryError(error.message);}
  }
  const poiCount=points.length;
  return <div className="content-stack">
    <div className="section-title"><div><Label>EXPLORAÇÃO GEOGRÁFICA</Label><h1>Descubra seu território</h1><p>Explore pontos mapeados e indicadores de acesso dos setores censitários da amostra.</p></div><Tag kind="positive">Dados públicos · amostra v0</Tag></div>
    <div className="filter-card map-filter-card">
      <Controls districtId={districtId} setDistrictId={setDistrictId} category={category} setCategory={setCategory} includeAll/>
      <label>Fonte dos estabelecimentos
        <span className="select-wrap"><Layers3 size={16}/><select value={source} onChange={e=>setSource(e.target.value)}>
          <option value="all">Todas as fontes (sem somar)</option><option value="osm">OpenStreetMap</option><option value="overture">Overture Maps</option>
        </select><ChevronDown size={15}/></span>
      </label>
      <label>Confiança Overture
        <span className="select-wrap"><ShieldCheck size={16}/><select value={minimumConfidence} onChange={e=>setMinimumConfidence(e.target.value)}>
          <option value="0.75">≥ 0,75 (padrão)</option><option value="0.90">≥ 0,90</option><option value="0.50">≥ 0,50</option><option value="all">Todas</option>
        </select><ChevronDown size={15}/></span>
      </label>
    </div>
    <div className="map-toolbar">
      <div className="map-toggle" role="group" aria-label="Camada do mapa">
        <button type="button" className={mode==='establishments'?'selected':''} onClick={()=>setMode('establishments')}><Store size={15}/> Estabelecimentos</button>
        <button type="button" className={mode==='access'?'selected':''} onClick={()=>setMode('access')}><Layers3 size={15}/> Acesso por setor</button>
      </div>
      <label className="map-search"><Search size={16}/><input value={searchText} onChange={e=>setSearchText(e.target.value)} placeholder="Buscar nome do estabelecimento" aria-label="Buscar estabelecimento"/></label>
      <label className="geojson-upload"><MapPinned size={15}/> Importar limites (GeoJSON)<input type="file" accept=".json,.geojson,application/geo+json" onChange={uploadBoundaries}/></label>
    </div>
    {boundaryError && <div className="map-message error" role="alert"><Info size={16}/>{boundaryError}</div>}
    {boundaryNotice && <div className="map-message success"><CheckCircle2 size={16}/>{boundaryNotice}</div>}
    <div className="columns map-layout">
      <Card title={mode==='establishments'?'Mapa de estabelecimentos':'Distância ao serviço por setor'} sub={mode==='establishments'?'Pontos georreferenciados da amostra; cores indicam fonte.':'Cada círculo representa o ponto representativo de um setor; distância em linha reta até Overture ≥ 0,75.'} className="map-panel">
        {mode==='access' && <label className="layer-checkbox"><input type="checkbox" checked={showPointsInAccess} onChange={e=>setShowPointsInAccess(e.target.checked)}/> Sobrepor estabelecimentos filtrados</label>}
        <TerritoryMap points={points} sectors={sectors} mode={mode} showPointsInAccess={showPointsInAccess} category={category} districtId={districtId} boundaries={boundaries} boundaryVersion={boundaryVersion} onSelectDistrict={setDistrictId}/>
        {mode==='establishments' ? <div className="map-legend"><span><i className="dot green"/> Overture</span><span><i className="dot blue"/> OpenStreetMap</span><span className="legend-count">{formatNumber(poiCount)} pontos exibidos</span></div>
          : <div className="map-legend"><span><i className="dot green"/> ≤ 500 m</span><span><i className="dot amber"/> 501–1.000 m</span><span><i className="dot red"/> &gt; 1.000 m</span><span><i className="dot gray"/> Sem dados</span><span className="legend-count">{formatNumber(sectors.length)} setores na amostra</span></div>}
        <InfoStrip>{boundaries ? `${districtsWithGeometry} polígonos carregados de fonte externa. Confira a origem e a versão do arquivo antes de citar os limites.` : 'O ZIP não contém polígonos de distritos. Importe um GeoJSON com CD_DIST e coordenadas EPSG:4326 para desenhar os limites contidos no arquivo.'}</InfoStrip>
      </Card>
      <div className="right-column">
        <Card title="Leitura do território" sub={district?.district_name || 'Resumo da amostra de três distritos'}>
          <div className="stat-stack">
            {district && <><div><span>População (Censo 2022)</span><strong>{formatNumber(district.population)}</strong></div><div><span>Overture ≥ 0,75 (base original)</span><strong>{formatNumber(m.overtureHighConfidence)}</strong></div><div><span>Oferta / 10 mil habitantes</span><strong>{formatNumber(m.overturePer10k,2)}</strong></div><div><span>OSM (base original; separado)</span><strong>{formatNumber(m.osmCount)}</strong></div></>}
            <div><span>Estabelecimentos após filtros</span><strong>{formatNumber(poiCount)}</strong></div>
            <div><span>Setores na amostra</span><strong>{formatNumber(sectors.length)}</strong></div>
            {mode==='access' && <><div><span>Setores com distância e população</span><strong>{formatNumber(summary.validSectors)}</strong></div><div><span>Distância mediana (linha reta)</span><strong>{summary.medianDistance===null?'Sem dados':`${formatNumber(summary.medianDistance)} m`}</strong></div><div><span>População em setores com ponto a ≤ 1 km</span><strong>{summary.approxPopulationNear1km===null?'Sem dados':`${formatNumber(summary.approxPopulationNear1km,1)}%`}</strong></div></>}
          </div>
        </Card>
        <div className="caution"><Info size={19}/><div><strong>Como interpretar</strong><p>{mode==='access'?'As distâncias são do ponto representativo do setor até o estabelecimento Overture mais próximo (≥ 0,75), em linha reta. Não representam o trajeto de caminhada nem a localização individual da população.':'Os marcadores não são uma lista completa dos estabelecimentos existentes nem comprovam funcionamento atual. Um mesmo local pode estar presente nas duas fontes.'}</p></div></div>
        <Card title="Próximos dados" sub="Integração com Renan"><p className="small-copy">O mapa já aceita GeoJSON com limites distritais. Para tornar a camada permanente, Renan pode exportar sua malha oficial e salvar em <code>frontend/public/data/districts.geojson</code>, em EPSG:4326.</p></Card>
      </div>
    </div>
  </div>;
}
function Comparison({ category,setCategory }) {
 const [selected,setSelected]=useState(['355030837','355030853','355030880']);
 const data=demoDistricts.filter(d=>selected.includes(d.district_code)).map(d=>({name:d.district_name, per10k:measures(d,category).overturePer10k, osm:measures(d,category).osmCount, overture:measures(d,category).overtureHighConfidence}));
 return <div className="content-stack">
  <div className="section-title"><div><Label>ANÁLISE COMPARATIVA</Label><h1>Coloque os dados lado a lado</h1><p>Compare a disponibilidade mapeada por categoria entre distritos.</p></div></div>
  <div className="filter-card compare-filters">
    <label>Categoria comercial<span className="select-wrap"><Store size={16}/><select value={category} onChange={e=>setCategory(e.target.value)}>{categories.map(c=><option key={c.id} value={c.id}>{c.label}</option>)}</select><ChevronDown size={15}/></span></label>
    <div className="checks"><span>Distritos</span>{DISTRICTS.map(d=><label key={d.id}><input type="checkbox" checked={selected.includes(d.id)} onChange={e=>setSelected(curr=>e.target.checked?[...curr,d.id]:curr.filter(x=>x!==d.id))}/>{d.name}</label>)}</div>
  </div>
  {data.length===0 ? <EmptyState title="Escolha pelo menos um distrito" text="Marque os distritos que deseja comparar."/> : <>
  <Card title="Oferta mapeada por 10 mil habitantes" sub="Overture Maps · confiança ≥ 0,75 · método descritivo">
    <div className="chart-area"><ResponsiveContainer width="100%" height="100%"><BarChart data={data} margin={{top:12,right:20,left:0,bottom:4}}>
      <CartesianGrid strokeDasharray="4 5" vertical={false} stroke="#e8edf0"/><XAxis dataKey="name" tick={{fontSize:12,fill:'#637381'}} axisLine={false} tickLine={false}/>
      <YAxis tick={{fontSize:11,fill:'#637381'}} axisLine={false} tickLine={false}/>
      <Tooltip formatter={v=>[formatNumber(v,2),'Por 10 mil habitantes']} contentStyle={{borderRadius:12,border:'1px solid #e2e9ec'}} />
      <Bar dataKey="per10k" name="Oferta / 10 mil" fill="#10a88e" radius={[7,7,0,0]} maxBarSize={90}/>
    </BarChart></ResponsiveContainer></div>
  </Card>
  <Card title="Indicadores por região" sub="Sem misturar fontes de estabelecimentos">
    <div className="table-scroll"><table><thead><tr><th>Distrito</th><th>População</th><th>Overture ≥ 0,75</th><th>OpenStreetMap</th><th>Overture / 10 mil</th></tr></thead><tbody>
      {demoDistricts.filter(d=>selected.includes(d.district_code)).map(d=>{const m=measures(d,category);return <tr key={d.district_code}><td><strong>{d.district_name}</strong></td><td>{formatNumber(d.population)}</td><td>{formatNumber(m.overtureHighConfidence)}</td><td>{formatNumber(m.osmCount)}</td><td>{formatNumber(m.overturePer10k,2)}</td></tr>;})}
    </tbody></table></div><InfoStrip>O ranking é apenas uma comparação da oferta registrada por habitante. O índice de oportunidade ainda depende da integração do algoritmo do JV.</InfoStrip>
  </Card>
 </>}
 </div>;
}
function Resident({districtId,setDistrictId}) {
 const [category,setCategory]=useState('pharmacy');
 const [importance,setImportance]=useState('alta');
 const [comment,setComment]=useState('');
 const [summary,setSummary]=useState({total:0,items:[]});
 const [pending,setPending]=useState(false);
 const [success,setSuccess]=useState('');
 const [error,setError]=useState('');
 const [loading,setLoading]=useState(true);
 const [mode,setMode]=useState(feedbackApiUrl() ? 'api' : 'local');
 const [refresh,setRefresh]=useState(0);
 const [showAll,setShowAll]=useState(false);
 const selectedDistrict = districtId==='all' ? DISTRICTS[0].id : districtId;
 useEffect(()=>{let alive=true;setLoading(true);getResidentSummary().then(result=>{
   if(alive){setSummary(result.summary);setMode(result.mode);setError('');}
 }).catch(err=>{if(alive)setError(err.message||'Falha ao carregar os relatos.');})
 .finally(()=>{if(alive)setLoading(false);});return()=>{alive=false;};},[refresh]);
 const handleSubmit=async e=>{
   e.preventDefault();
   if(pending)return;
   setPending(true);setError('');setSuccess('');
   try {
     const saved=await submitResidentNeed({district_id:selectedDistrict,business_category:category,importance,comment});
     setComment('');setMode(saved.mode);
     setSuccess(saved.mode==='api'?'Relato registrado na API com sucesso. Obrigado por participar!':'Registro de demonstração salvo neste navegador. Ele não foi enviado à equipe.');
     setRefresh(v=>v+1);
   } catch(err) { setError(err.message||'Não foi possível registrar a necessidade.'); }
   finally {setPending(false);}
 };
 const handleClear=()=>{
   if(!window.confirm('Excluir todos os registros locais de demonstração deste navegador?'))return;
   try{clearLocalResidentNeeds();setSuccess('Registros de demonstração apagados deste navegador.');setError('');setRefresh(v=>v+1);}
   catch(err){setError(err.message);setSuccess('');}
 };
 const rows=summary.items.filter(r=>showAll || r.district_id===selectedDistrict);
 const visibleTotal=rows.reduce((n,r)=>n+r.total,0);
 const categoryLabel=id=>categories.find(c=>c.id===id)?.label||id;
 const districtLabel=id=>DISTRICTS.find(d=>d.id===id)?.name||id;
 return <div className="content-stack">
   <div className="section-title"><div><Label>PARTICIPAÇÃO CIDADÃ</Label><h1>A voz do morador importa</h1><p>Registre os serviços que fazem falta e conheça os relatos agregados da região.</p></div><Tag kind="quiet">{mode==='local'?'Demonstração local':'API de participação'}</Tag></div>
   <div className="columns resident-layout">
     <Card title="Qual serviço faz falta por perto?" sub="Não pedimos nome, endereço, telefone ou e-mail.">
       <form className="feedback-form" onSubmit={handleSubmit}>
         <label>Em qual distrito você mora?<span className="select-wrap"><MapPinned size={16}/><select value={selectedDistrict} onChange={e=>{setDistrictId(e.target.value);setSuccess('');}}>{DISTRICTS.map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select><ChevronDown size={15}/></span></label>
         <label>Qual tipo de serviço você gostaria de encontrar?<span className="select-wrap"><Store size={16}/><select value={category} onChange={e=>setCategory(e.target.value)}>{categories.map(c=><option key={c.id} value={c.id}>{c.label}</option>)}</select><ChevronDown size={15}/></span></label>
         <label>Qual a importância dessa necessidade?<span className="select-wrap"><TrendingUp size={16}/><select value={importance} onChange={e=>setImportance(e.target.value)}><option value="baixa">Baixa</option><option value="media">Média</option><option value="alta">Alta</option></select><ChevronDown size={15}/></span></label>
         <label>Comentário opcional <small>(até 300 caracteres; não inclua dados pessoais)</small><textarea value={comment} onChange={e=>setComment(e.target.value)} maxLength={300} placeholder="Conte mais sobre a necessidade (opcional)" rows={4}/><small className="feedback-counter">{comment.length}/300 caracteres</small></label>
         <p className="feedback-privacy">{mode==='local'?'Modo demonstração: distrito, categoria e importância ficam apenas neste navegador. O comentário não é salvo.':'Modo API: os dados são enviados ao servidor configurado pela equipe, incluindo o comentário se preenchido.'}</p>
         <button className="button dark" type="submit" disabled={pending}>{pending?'Registrando...':'Registrar necessidade'} <Send size={16}/></button>
       </form>
       {success && <div className="feedback-alert success" role="status"><CheckCircle2 size={17}/><span>{success}</span></div>}
       {error && <div className="feedback-alert error" role="alert"><Info size={17}/><span>{error}</span></div>}
     </Card>
     <div className="right-column">
       <div className="citizen-card"><div className="citizen-icon"><Users size={27}/></div><h3>Comunidades mais ouvidas, territórios mais visíveis.</h3><p>Relatos voluntários sinalizam percepções locais, mas não representam pesquisa estatisticamente representativa nem demanda comercial comprovada.</p></div>
       <Card title="Registros agregados" sub={mode==='local'?'Somente neste navegador (teste)':'Recebidos da API configurada'}>
         <div className="session-count">{loading?'…':formatNumber(visibleTotal)}</div>
         <p className="small-copy">{showAll?'Total dos distritos selecionados na amostra':'Total de relatos no distrito selecionado'} · {mode==='local'?'Demonstração local':'API configurada'}</p>
         <div className="feedback-actions"><label className="feedback-toggle"><input type="checkbox" checked={showAll} onChange={e=>setShowAll(e.target.checked)}/> Ver todos os distritos</label>
         {mode==='local' && <button type="button" className="feedback-clear" onClick={handleClear} disabled={loading||summary.total===0}>Limpar registros de teste</button>}</div>
       </Card>
     </div>
   </div>
   <Card title="Necessidades relatadas por categoria" sub={mode==='local'?'Somente registros deste navegador · não representam a população':'Dados agregados da API · amostragem voluntária'}>
     {loading ? <p className="small-copy">Carregando os relatos...</p> : rows.length===0 ? <EmptyState title="Ainda não existem relatos para esta seleção" text="Registre uma necessidade para visualizar os dados agregados."/> :
      <div className="table-scroll"><table><thead><tr><th>Região</th><th>Categoria</th><th>Relatos</th><th>Alta</th><th>Média</th><th>Baixa</th></tr></thead><tbody>{rows.map(r=><tr key={`${r.district_id}-${r.business_category}`}><td><strong>{districtLabel(r.district_id)}</strong></td><td>{categoryLabel(r.business_category)}</td><td><strong>{formatNumber(r.total)}</strong></td><td>{formatNumber(r.alta)}</td><td>{formatNumber(r.media)}</td><td>{formatNumber(r.baixa)}</td></tr>)}</tbody></table></div>}
     <div className="feedback-footnote"><Info size={15}/><span>Essas contagens refletem apenas participações voluntárias na base mostrada, não o número real de moradores que necessitam do serviço.</span></div>
   </Card>
 </div>;
}
export default function App() {
 const [page,setPage]=useState('inicio');
 const [districtId,setDistrictId]=useState(DISTRICTS[0].id);
 const [category,setCategory]=useState('pharmacy');
 const [menuOpen,setMenuOpen]=useState(false);
 const [lupaOpen,setLupaOpen]=useState(false);
 const district=demoDistricts.find(d=>d.district_code===districtId)||demoDistricts[0];
 const chat=useLupaChat(district,category);
 const safeSetPage=(next)=>{setLupaOpen(false);setPage(next);window.scrollTo({top:0,behavior:'smooth'});};
 return <div className="app-shell">
  <Sidebar page={page} setPage={safeSetPage} open={menuOpen} close={()=>setMenuOpen(false)}/>
  <main className="main">
    <Header page={page} onMenu={()=>setMenuOpen(true)}/>
    <div className="main-content">
      {page==='inicio' && <Dashboard district={district} category={category} setPage={safeSetPage} setDistrictId={setDistrictId} setCategory={setCategory}/>}
      {page==='explorar' && <Explorer districtId={districtId} setDistrictId={setDistrictId} category={category} setCategory={setCategory}/>}
      {page==='comparar' && <Comparison category={category} setCategory={setCategory}/>}
      {page==='morador' && <Resident districtId={districtId} setDistrictId={setDistrictId}/>}
      {page==='lupa' && <LupaPage chat={chat} district={district} category={category} districts={DISTRICTS} districtId={districtId} setDistrictId={setDistrictId} setCategory={setCategory}/>}
      <footer className="footer"><span>© APOKET · Global Solution FIAP 2026.2</span><span>Dados de amostra v0 · {new Date(demoMetadata.generated_at_utc).toLocaleDateString('pt-BR',{timeZone:'UTC'})}</span></footer>
    </div>
  </main>
  {page!=='lupa' && <LupaDock chat={chat} district={district} category={category} open={lupaOpen} setOpen={setLupaOpen} onFullPage={()=>safeSetPage('lupa')}/>}
 </div>;
}
