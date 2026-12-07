'use strict';
// SIMULIERTE DATEN – keine realen Ergebnisse. No network, no external libraries.
const CHANNELS=['google','meta','linkedin','social','seo','email','direct'];
const LABELS={google:'Google Ads',meta:'Meta Ads',linkedin:'LinkedIn Ads',social:'Organic social',seo:'SEO / organic',email:'Email',direct:'Direct'};
const MONTHS=['2027-03','2027-04','2027-05','2027-06','2027-07','2027-08','2027-09','2027-10'];
const SHORT=['Mar','Apr','May','Jun','Jul','Aug','Sep','Oct'];
const FULL=['March','April','May','June','July','August','September','October'];
const SCHEMA=['status','start','end','channel','impressions','clicks','spend_rappen','leads','test_ride','service_online','service_offline','b2b_leads','calls','care_add','care_cancel','b2b_contracts','doi_add','doi_remove','downloads','reach','engagements','saves','link_clicks','email_opens','email_clicks'];
const $=id=>document.getElementById(id),fmt=(x,d=0)=>x===null||!Number.isFinite(x)?'–':new Intl.NumberFormat('de-CH',{minimumFractionDigits:d,maximumFractionDigits:d}).format(x);
const sum=(rs,k)=>rs.reduce((a,r)=>a+(r[k]??0),0),div=(a,b)=>b?a/b:null;
const between=(rs,a,b,channel='all')=>rs.filter(r=>r.start.slice(0,7)>=a&&r.start.slice(0,7)<=b&&(channel==='all'||r.channel===channel));
function aggregate(rs){const paid=rs.filter(r=>CHANNELS.indexOf(r.channel)<3),known=rs.filter(r=>r.impressions!==null),spend=sum(rs,'spend_rappen')/100,leads=sum(rs,'leads'),online=sum(rs,'service_online'),offline=sum(rs,'service_offline');return {spend,leads,rides:sum(rs,'test_ride'),appointments:sum(rs,'test_ride')+online,clicks:sum(rs,'clicks'),impressions:known.length?sum(known,'impressions'):null,online,offline,serviceShare:rs.some(x=>x.channel==='direct')?div(online*100,online+offline):null,cpl:paid.length?div(sum(paid,'spend_rappen')/100,sum(paid,'leads')):null};}
function goals(rs,end){const r=between(rs,MONTHS[0],end),a=aggregate(r),g=aggregate(r.filter(x=>x.channel==='google'));return {Z1:a.rides,Z2:a.serviceShare,Z3:310+sum(r,'care_add')-sum(r,'care_cancel'),Z4:sum(r,'b2b_contracts'),Z5:g.cpl,Z6:2400+sum(r,'doi_add')-sum(r,'doi_remove')};}
function validate(rows){
 if(!Array.isArray(rows)||!rows.length)throw Error('Empty file.');
 const seen=new Set(),blocks=new Map();
 for(const r of rows){
  if(r.status!=='SIMULIERT'||!CHANNELS.includes(r.channel))throw Error('Only the original SIMULIERT status and known channels are allowed.');
  const month=r.start.slice(0,7),m=MONTHS.indexOf(month),d=Number(r.start.slice(8)),last=new Date(Date.UTC(2027,m+3,0)).getUTCDate();
  if(m<0||![1,8,15,22,29].includes(d)||d>last||r.start!==month+'-'+String(d).padStart(2,'0')||r.end!==month+'-'+String(Math.min(d+6,last)).padStart(2,'0'))throw Error('Invalid monthly block.');
  const key=r.start+'|'+r.channel;if(seen.has(key))throw Error('Duplicate channel block.');seen.add(key);blocks.set(r.start,(blocks.get(r.start)||0)+1);
  for(const k of SCHEMA.slice(4)){const v=r[k];if(k==='impressions'&&r.channel==='direct'){if(v!==null)throw Error('Direct: impressions must be empty.');continue;}if(!Number.isSafeInteger(v)||v<0)throw Error('Invalid number: '+k);}
  if(r.channel==='direct'?r.impressions!==null:r.clicks>r.impressions)throw Error('Invalid exposure.');
  if(CHANNELS.indexOf(r.channel)>2&&r.spend_rappen!==0)throw Error('Organic channel with media costs.');
  if(r.leads!==r.test_ride+r.service_online+r.b2b_leads+r.calls||r.leads>r.clicks)throw Error('Inconsistent lead totals.');
 }
 if(blocks.size!==40||[...blocks.values()].some(n=>n!==7))throw Error('All 40 monthly blocks with 7 channels each are required.');
 for(const m of MONTHS){const g=goals(rows,m);if(g.Z3<0||g.Z6<0)throw Error('Negative balance.');}
 return rows;
}
function parseCSV(s){
 const lines=s.replace(/^\uFEFF/,'').trim().split(/\r?\n/);const parse=line=>line.split(',').map(x=>x.replace(/^"|"$/g,''));
 if(parse(lines.shift()).join(',')!==SCHEMA.join(','))throw Error('Columns do not match the data schema.');
 return validate(lines.map(l=>{const cells=parse(l);if(cells.length!==SCHEMA.length)throw Error('Incorrect number of columns.');return Object.fromEntries(SCHEMA.map((k,i)=>[k,i<4?cells[i]:cells[i]===''?null:/^\d+$/.test(cells[i])?Number(cells[i]):NaN]));}));
}
const toCSV=rs=>SCHEMA.join(',')+'\n'+rs.map(r=>SCHEMA.map(k=>r[k]??'').join(',')).join('\n')+'\n';
const el=(tag,cls,txt)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(txt!==undefined)n.textContent=txt;return n;};
const svg=(w,h,title)=>{const n=document.createElementNS('http://www.w3.org/2000/svg','svg');n.setAttribute('viewBox','0 0 '+w+' '+h);n.setAttribute('class','chart');n.setAttribute('role','img');n.setAttribute('aria-label',title+' – SIMULATED');return n;};
function shape(parent,tag,attrs,txt){const n=document.createElementNS('http://www.w3.org/2000/svg',tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,v));if(txt!==undefined)n.textContent=txt;parent.append(n);return n;}
const PETROL='#0F5257',INK='#23272B',GRID='#d8d8ce',GREEN='#7FA36B';
let data=validate(window.DEMO_DATA),selected=[];
const defs=[['spend','Media costs','CHF',2],['leads','Unique leads','',0],['rides','Test rides','',0],['appointments','Online appointments','',0],['clicks','Clicks / visits','',0],['impressions','Impressions','',0],['cpl','Paid CPL','CHF',2],['serviceShare','Online service share','%',1]];
function value(v,unit,d){if(v===null)return '–';return (unit==='CHF'?'CHF ':'')+fmt(v,d)+(unit==='%'?' %':'');}
function renderCards(a,p){const container=$('cards');container.replaceChildren();for(const [k,label,unit,d] of defs){const n=el('article','kpi');n.dataset.metric=k;const raw=a[k];n.dataset.value=raw===null?'':String(raw);n.append(el('div','label',label),el('strong','',value(raw,unit,d)));const prev=p?.[k]??null;const delta=prev===null||raw===null?'No comparable previous period':prev===0?'Previous period: '+value(prev,unit,d): (raw>=prev?'+':'')+fmt(100*(raw-prev)/Math.abs(prev),1)+' % · previously '+value(prev,unit,d);n.append(el('div','delta',delta));container.append(n);}}
function trend(rs,a,b){
 const metric=$('trendMetric').value,def=defs.find(x=>x[0]===metric),points=MONTHS.filter(m=>m>=a&&m<=b).map(m=>[m,aggregate(between(rs,m,m))[metric]]);
 const w=620,h=280,x0=74,y0=22,x1=600,y1=224,max=Math.max(1,...points.map(x=>x[1])),scale=Math.ceil(max/4/Math.pow(10,Math.floor(Math.log10(max/4||1))))*Math.pow(10,Math.floor(Math.log10(max/4||1)))*4;
 const chart=svg(w,h,def[1]+' per month');for(let i=0;i<=4;i++){const y=y1-(y1-y0)*i/4;shape(chart,'line',{x1:x0,x2:x1,y1:y,y2:y,stroke:GRID});shape(chart,'text',{x:x0-9,y:y+4,'text-anchor':'end','font-size':12,fill:INK},fmt(scale*i/4));}
 const xy=points.map(([m,v],i)=>[points.length===1?(x0+x1)/2:x0+i*(x1-x0)/(points.length-1),y1-v/scale*(y1-y0),m,v]);if(xy.length>1)shape(chart,'polyline',{points:xy.map(p=>p.slice(0,2).join(',')).join(' '),stroke:PETROL,'stroke-width':3,fill:'none','stroke-linejoin':'round'});
 for(const [x,y,m,v] of xy){const g=shape(chart,'circle',{cx:x,cy:y,r:5,fill:PETROL});shape(g,'title',{},m+': '+fmt(v,metric==='spend'?2:0));shape(chart,'text',{x,y:Math.max(13,y-10),'text-anchor':'middle','font-size':12,fill:INK},fmt(v,metric==='spend'?0:0));shape(chart,'text',{x,y:246,'text-anchor':'middle','font-size':12,fill:INK},SHORT[MONTHS.indexOf(m)]);}
 shape(chart,'text',{x:(x0+x1)/2,y:274,'text-anchor':'middle','font-size':12,fill:INK},'Month 2027');shape(chart,'text',{x:12,y:130,transform:'rotate(-90 12 130)','text-anchor':'middle','font-size':12,fill:INK},def[1]+(metric==='spend'?' (CHF)':''));
 $('trend').replaceChildren(chart,legend(def[1]+' · SIMULATED'));
}
function legend(t){const n=el('div','legend');n.append(el('span','swatch'),el('span','',t));return n;}
function funnel(rs){const n=$('funnel');n.replaceChildren();const known=rs.filter(r=>r.channel!=='direct');if(!known.length){n.append(el('p','empty','Direct has no impression data; no comparable funnel.'));return;}
 const a=aggregate(known),v=[['Impressions / deliveries',a.impressions],['Clicks',a.clicks],['Leads',a.leads],['Online appointments',a.appointments]];v.forEach(([label,num],i)=>{const g=el('div','funnel-stage');g.dataset.stage=i;g.dataset.value=num;const h=el('div','fhead');h.append(el('span','',label),el('span','',fmt(num)));const track=el('div','track'),fill=el('div','fill');fill.style.width=(a.impressions?100*num/a.impressions:0)+'%';track.append(fill);g.append(h,track,el('small','',i?((div(num*100,v[i-1][1])===null?'–':fmt(div(num*100,v[i-1][1]),1)+' %')+' of previous stage'):'Base: non-unique impressions'));n.append(g);});
}
function bars(target,items,unit){const w=580,step=35,h=items.length*step+58,x0=145,x1=485,y0=12,max=Math.max(1,...items.map(x=>x[1]??0)),limit=max*1.12;const chart=svg(w,h,unit+' per channel');for(let i=0;i<=4;i++){const x=x0+(x1-x0)*i/4;shape(chart,'line',{x1:x,x2:x,y1:0,y2:h-35,stroke:GRID});shape(chart,'text',{x,y:h-17,'text-anchor':'middle','font-size':11,fill:INK},fmt(limit*i/4,unit==='CHF'?1:0));}
 items.forEach(([k,v],i)=>{const y=y0+i*step;shape(chart,'text',{x:x0-9,y:y+13,'text-anchor':'end','font-size':13,fill:INK},LABELS[k]);if(v!==null){shape(chart,'rect',{x:x0,y,width:Math.max(0,(x1-x0)*v/limit),height:18,rx:3,fill:PETROL});shape(chart,'text',{x:Math.min(x1+12,x0+(x1-x0)*v/limit+7),y:y+13,'font-size':12,fill:INK},fmt(v,unit==='CHF'?2:0));}else shape(chart,'text',{x:x0+6,y:y+13,'font-size':12,fill:INK},'n/a');});shape(chart,'text',{x:(x0+x1)/2,y:h-1,'text-anchor':'middle','font-size':12,fill:INK},unit);$(target).replaceChildren(chart,legend(unit+' · SIMULATED'));}
function channelCompare(rs,channel){const list=CHANNELS.filter(c=>channel==='all'||c===channel),items=list.map(c=>[c,aggregate(rs.filter(r=>r.channel===c))]);bars('channelChart',items.map(([c,a])=>[c,a.leads]),'Leads');bars('cplChart',items.map(([c,a])=>[c,a.cpl]),'CHF');const body=$('channelRows');body.replaceChildren();for(const [c,a] of items){const tr=el('tr');tr.dataset.channel=c;tr.dataset.cpl=a.cpl===null?'':String(a.cpl);for(const t of [LABELS[c],fmt(a.spend,2),fmt(a.clicks),fmt(a.leads),fmt(a.appointments),fmt(a.cpl,2)])tr.append(el('td','',t));body.append(tr);}}
function renderGoals(end){const v=goals(data,end),defs=[['Z1','Test ride bookings',680,'',0],['Z2','Online service share',40,'%',1],['Z3','Active Care subscriptions',450,'',0],['Z4','New employer contracts',15,'',0],['Z5','Search CPL',35,'CHF',2],['Z6','Newsletter contacts',3500,'',0]];$('goalScope').textContent='Business-wide · 1 March to end of '+FULL[MONTHS.indexOf(end)]+' 2027 · all channels regardless of filter. Target = season end, not a monthly target.';
 const n=$('goals');n.replaceChildren();for(const [id,label,target,unit,d] of defs){const current=v[id],lower=id==='Z5',ratio=current===null?null:lower?(current===0?1:target/current):current/target;const g=el('article','goal');g.dataset.goal=id;g.dataset.value=current===null?'':String(current);g.append(el('h3','',id+' · '+label),el('strong','',value(current,unit,d)),el('small','',(lower?'Target ≤ ':'Target ≥ ')+value(target,unit,d)));const t=el('div','track'),f=el('div','fill'+(ratio!==null&&ratio<1?' below':''));f.style.width=(ratio===null?0:Math.min(100,100*ratio))+'%';t.append(f);g.append(t,el('small','',ratio===null?'No measurement basis':lower?(current<=target?'At or below CPL target':'Above CPL target'):fmt(100*ratio,1)+' % of seasonal target'));n.append(g);}}
function render(){const a=$('from').value,b=$('to').value,c=$('channel').value,ai=MONTHS.indexOf(a),bi=MONTHS.indexOf(b),n=bi-ai+1;selected=between(data,a,b,c);const prior=ai>=n?between(data,MONTHS[ai-n],MONTHS[ai-1],c):null;$('range').textContent=FULL[ai]+' – '+FULL[bi]+' 2027 · '+(c==='all'?'All channels':LABELS[c])+' · '+selected.length+' data rows · '+(prior?'Comparison: '+FULL[ai-n]+' – '+FULL[ai-1]+' 2027':'no complete prior period in dataset');renderCards(aggregate(selected),prior?aggregate(prior):null);trend(selected,a,b);funnel(selected);channelCompare(selected,c);renderGoals(b);renderEngagement(selected);}
function renderEngagement(rs){
 const social=rs.filter(r=>['meta','social'].includes(r.channel)), email=rs.filter(r=>r.channel==='email');
 const metrics=[['Reach (not deduplicated)',social.length?sum(social,'reach'):null,''],['Engagement rate',social.length?div(100*sum(social,'engagements'),sum(social,'impressions')):null,'%'],['Saves',social.length?sum(social,'saves'):null,''],['Social link clicks',social.length?sum(social,'link_clicks'):null,''],['Email open rate (proxy)',email.length?div(100*sum(email,'email_opens'),sum(email,'impressions')):null,'%'],['Email click rate',email.length?div(100*sum(email,'email_clicks'),sum(email,'impressions')):null,'%']];
 const n=$('engagement');n.replaceChildren();for(const [label,val,unit] of metrics){const box=el('article','kpi');box.append(el('div','label',label),el('strong','',value(val,unit,unit?1:0)));n.append(box);}
}
function option(s,v,t){const o=el('option','',t);o.value=v;s.append(o);}
for(const id of ['from','to'])MONTHS.forEach((m,i)=>option($(id),m,FULL[i]+' 2027'));option($('channel'),'all','All channels');CHANNELS.forEach(c=>option($('channel'),c,LABELS[c]));
$('from').value=MONTHS[0];$('to').value=MONTHS[7];
$('from').addEventListener('change',()=>{if($('from').value>$('to').value)$('to').value=$('from').value;render();});
$('to').addEventListener('change',()=>{if($('to').value<$('from').value)$('from').value=$('to').value;render();});
$('channel').addEventListener('change',render);$('trendMetric').addEventListener('change',render);
$('reset').addEventListener('click',()=>{data=validate(window.DEMO_DATA);$('from').value=MONTHS[0];$('to').value=MONTHS[7];$('channel').value='all';$('notice').className='notice';$('notice').textContent='Original synthetic dataset restored.';render();});
$('export').addEventListener('click',()=>{const u=URL.createObjectURL(new Blob([toCSV(selected)],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=u;a.download='SIMULIERT-'+$('from').value+'-'+$('to').value+'-'+$('channel').value+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);});
$('import').addEventListener('change',async e=>{const file=e.target.files[0];if(!file)return;try{if(file.size>2000000)throw Error('File too large.');const next=parseCSV(await file.text());data=next;$('notice').className='notice';$('notice').textContent='SIMULATED CSV dataset loaded locally: '+next.length+' rows.';render();}catch(err){$('notice').className='notice error';$('notice').textContent='Import rejected: '+err.message+' Previous data unchanged.';}finally{e.target.value='';}});
render();
