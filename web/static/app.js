const $ = id => document.getElementById(id);
let cities = [], snap = null, event = null, ga = null, initialTau = null;
let history = [], gaHistory = [], nn = 0, ready = false, running = false, busy = false, limit = 50;
const num = id => Number($(id).value);
const fmt = x => Number.isFinite(x) ? x.toFixed(2) : "—";

async function api(path, data = {}) {
    const response = await fetch("/api/" + path, {method:"POST",
        headers:{"Content-Type":"application/json"}, body:JSON.stringify(data)});
    const result = await response.json();
    if (!response.ok) throw Error(result.error || "Ошибка сервера");
    return result;
}

function controls() {
    for (const id of ["random","clear","apply","file","init","reset","n","seed","coords",
                      "n_ants","alpha","beta","rho","q","n_iter","variant","compare"])
        $(id).disabled = busy || running;
    for (const id of ["step","ant","run"])
        $(id).disabled = busy || running || !ready || (snap && snap.iteration >= limit);
    $("pause").disabled = !running;
}

async function action(fn) {
    if (busy) return;
    busy = true; controls(); $("error").textContent = "";
    try { await fn(); } catch(e) { running = false; $("error").textContent = e.message; }
    finally { busy = false; controls(); }
}

function clearResults() {
    snap = event = ga = initialTau = null;
    history = []; gaHistory = []; ready = false;
    $("phase").textContent = "—"; $("candidates").replaceChildren();
    $("gaStats").textContent = ""; $("stats").textContent = "Подготовьте алгоритм.";
    drawAll(); controls();
}

function setCities(data) {
    cities = data.cities; nn = data.nn_length;
    $("coords").value = cities.map(c => c.join(", ")).join("\n");
    clearResults();
}

async function createCities(data) { setCities(await api("instance", data)); }

function parseCoords(text) {
    return text.trim().split(/\r?\n/).filter(x=>x.trim()).map(line=>{
        const values = line.trim().split(/[,;\s]+/).map(Number);
        if (values.length !== 2 || !values.every(Number.isFinite)) throw Error("Нужны две координаты на строку");
        return values;
    });
}

async function init() {
    await createCities({cities:parseCoords($("coords").value)});
    const params = {};
    for (const id of ["n_ants","alpha","beta","rho","q","n_iter","seed"]) params[id] = num(id);
    params.variant = $("variant").value;
    const r = await api("init",params);
    initialTau = r.tau; limit = params.n_iter; ready = true;
    $("stats").textContent = "Итерация 0 / " + limit;
    drawAll();
}

// Перевод координат задачи в пиксели с сохранением пропорций.
function transform(canvas) {
    const xs = cities.map(c=>c[0]), ys = cities.map(c=>c[1]);
    const minX = Math.min(0,...xs), minY = Math.min(0,...ys);
    const maxX = Math.max(100,...xs), maxY = Math.max(100,...ys);
    const s = Math.min((canvas.width-60)/(maxX-minX),(canvas.height-60)/(maxY-minY));
    return {s,minX,minY,point:([x,y])=>[30+(x-minX)*s,30+(y-minY)*s]};
}

function drawMap(canvas, data, isGA=false) {
    const ctx = canvas.getContext("2d"), t = transform(canvas);
    ctx.clearRect(0,0,canvas.width,canvas.height);
    const points = cities.map(t.point);
    function line(a,b,color,width,dash=[]) {
        if (!points[a] || !points[b]) return;
        ctx.beginPath(); ctx.strokeStyle=color; ctx.lineWidth=width; ctx.setLineDash(dash);
        ctx.moveTo(...points[a]);ctx.lineTo(...points[b]);ctx.stroke();ctx.setLineDash([]);
    }
    function route(tour,color,width,closed=true,dash=[]) {
        for(let i=1;i<tour.length;i++) line(tour[i-1],tour[i],color,width,dash);
        if(closed && tour.length>1) line(tour.at(-1),tour[0],color,width,dash);
    }
    // Феромон рисуется первым: сильные следы толще и заметнее.
    const tau = data?.tau || initialTau;
    if(!isGA && $("pheromone").checked && tau) {
        const max = Math.max(...tau.flat());
        for(let i=0;i<points.length;i++) for(let j=i+1;j<points.length;j++){
            let v = max ? tau[i][j]/max : 0;
            if($("log").checked) v = Math.log1p(99*v)/Math.log(100);
            if(v>=.05) line(i,j,"rgba(30,110,190,"+(.05+.55*v)+")",.4+4*v);
        }
    }
    if(!isGA && $("paths").checked && data) data.tours.forEach((tour,i)=>route(tour,"hsla("+i*137+",65%,45%,.22)",1));
    if(!isGA && $("iterbest").checked && data) route(data.tours[data.lengths.indexOf(data.iter_best_length)],"#8b5cf6",2,true,[6,4]);
    if(data && (isGA || $("best").checked)) route(data.best_tour,"#16934f",3);
    const e = isGA ? null : event;
    if(e?.partial_tour) route(e.partial_tour,"#e98a16",3,e.phase==="tour_done");
    const candidates = new Map((e?.candidates||[]).map(c=>[c.city,c.p]));
    points.forEach(([x,y],i)=>{
        ctx.beginPath();ctx.arc(x,y,i===e?.current?9:5,0,Math.PI*2);
        ctx.fillStyle = candidates.has(i)?"rgba(230,125,20,"+(.25+.75*candidates.get(i))+")":e?.partial_tour?.includes(i)?"#97a3ad":"#17324e";
        ctx.fill();ctx.fillStyle="#17283d";ctx.font="12px Arial";
        ctx.fillText(String(i)+(candidates.has(i)?" ("+Math.round(100*candidates.get(i))+"%)":""),x+8,y-7);
    });
}

function drawChart() {
    const c=$("chart"), ctx=c.getContext("2d");
    ctx.clearRect(0,0,c.width,c.height);
    const vals=history.flatMap(h=>[h.best_length,h.mean_length]).concat(gaHistory.map(h=>h.best_length));
    if(!vals.length)return;
    const low=Math.min(...vals), high=Math.max(...vals), span=high-low||1;
    const end=Math.max(2,history.length,gaHistory.length);
    ctx.strokeStyle="#b9c9d8";ctx.beginPath();ctx.moveTo(60,12);ctx.lineTo(60,210);ctx.lineTo(830,210);ctx.stroke();
    ctx.fillStyle="#17283d";ctx.font="12px Arial";
    ctx.fillText(fmt(high),4,20);ctx.fillText(fmt(low),4,210);ctx.fillText("Итерации: "+end,720,230);
    function series(rows,key,color){
        ctx.beginPath();ctx.strokeStyle=color;ctx.lineWidth=2;
        rows.forEach((h,i)=>{const x=60+i*770/(end-1),y=210-(h[key]-low)*190/span; i?ctx.lineTo(x,y):ctx.moveTo(x,y);});
        ctx.stroke();
    }
    series(history,"best_length","#16934f");series(history,"mean_length","#2368a2");series(gaHistory,"best_length","#c74640");
}

function drawAll(){drawMap($("map"),snap);drawMap($("gaMap"),ga,true);drawChart();}

async function showSnapshot(data) {
    snap=data;event=null;history.push({best_length:data.best_length,mean_length:data.mean_length});
    $("phase").textContent="Феромон обновлён";$("candidates").replaceChildren();
    $("stats").textContent="Итерация "+data.iteration+" / "+limit+" | Лучший: "+fmt(data.best_length)+
         " | Средний: "+fmt(data.mean_length)+" | Время: "+fmt(data.time_ms)+" мс | Относительно NN: "+fmt(100*(nn-data.best_length)/nn)+"%";
    if($("compare").checked){
        ga=await api("ga_step");gaHistory.push({best_length:ga.best_length});$("gaStats").textContent=fmt(ga.best_length);
    }
    drawAll();
}

async function antStep() {
    const e=await api("ant_step");
    if(e.phase==="update"){await showSnapshot(e.snapshot);return;}
    event=e;
    $("phase").textContent="Муравей "+(e.ant+1)+": "+(e.phase==="move"?e.current+" → "+e.chosen:"маршрут длиной "+fmt(e.length));
    $("candidates").replaceChildren();
    for(const c of e.candidates||[]){
        const tr=document.createElement("tr");if(c.city===e.chosen)tr.className="chosen";
        for(const v of [c.city,fmt(c.distance),c.tau.toPrecision(4),fmt(c.p*100)+"%"]){
            const td=document.createElement("td");td.textContent=v;tr.append(td);
        }
        $("candidates").append(tr);
    }
    drawAll();
}

$("random").onclick=()=>action(()=>createCities({n:num("n"),seed:num("seed")}));
$("clear").onclick=()=>{cities=[];$("coords").value="";clearResults();};
$("apply").onclick=()=>action(()=>createCities({cities:parseCoords($("coords").value)}));
$("init").onclick=()=>action(init);
$("reset").onclick=()=>action(async()=>{await api("reset");clearResults();});
$("step").onclick=()=>action(async()=>showSnapshot(await api("step")));
$("ant").onclick=()=>action(antStep);
$("run").onclick=async()=>{
    running=true;controls();
    while(running && (!snap || snap.iteration<limit)){
        await action(async()=>showSnapshot(await api("step")));
        await new Promise(resolve=>setTimeout(resolve,num("speed")));
    }
    running=false;controls();
};
$("pause").onclick=()=>{running=false;controls();};
$("map").onclick=e=>{
    if(busy||running||cities.length>=50)return;
    const c=$("map"),r=c.getBoundingClientRect(),t=transform(c);
    cities.push([(e.clientX-r.left)*c.width/r.width/t.s+t.minX-30/t.s,
                 (e.clientY-r.top)*c.height/r.height/t.s+t.minY-30/t.s]);
    $("coords").value=cities.map(c=>c.join(", ")).join("\n");clearResults();
};
$("file").onchange=()=>action(async()=>{
    const f=$("file").files[0];if(!f)return;
    const text=await f.text();
    const data=f.name.toLowerCase().endsWith(".json")?JSON.parse(text):
        {cities:parseCoords(text.replace(/^\s*x\s*[,;]\s*y\s*\r?\n/i,""))};
    await createCities(data);
});
function download(url,name){const a=document.createElement("a");a.href=url;a.download=name;a.click();}
$("save").onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify({cities},null,2)],{type:"application/json"}));download(url,"cities.json");setTimeout(()=>URL.revokeObjectURL(url),1000);};
$("png").onclick=()=>download($("map").toDataURL(),"aco.png");
for(const id of ["pheromone","log","paths","iterbest","best"])$(id).onchange=drawAll;
$("compare").onchange=()=>{$("gaPanel").hidden=!$("compare").checked;if(snap && $("compare").checked){$("error").textContent="Для сравнения с одинакового старта нажмите Подготовить.";}drawAll();};
controls();action(()=>createCities({n:20,seed:42}));
