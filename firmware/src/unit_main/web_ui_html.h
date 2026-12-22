#pragma once

#include <pgmspace.h>

static const char WEB_UI_HTML[] PROGMEM = R"rawliteral(<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>HeavySim Cockpit Setup</title>
<style>
:root{
  --bg:#EFE9DE;--card:#F8F4EC;--head:#E5DCCB;--border:#D6CBB9;
  --text:#2B2118;--muted:#6B5B4D;--accent:#B85D3B;--accent-fg:#FAF6F0;
  --ok:#3A5230;--ok-bg:#E4EDE0;--warn:#8F5214;--warn-bg:#F4E7D5;
  --bad:#8D2E22;--bad-bg:#F4DDD9;--track:#E2D9C9;
}
body.dark{
  --bg:#1F1914;--card:#2A221B;--head:#342A22;--border:#4A3C31;
  --text:#EDE4D7;--muted:#B5A695;--accent:#C86D4B;--accent-fg:#1F1914;
  --ok:#7CA66A;--ok-bg:#293624;--warn:#D7964E;--warn-bg:#3B2C1D;
  --bad:#D66D60;--bad-bg:#3C2320;--track:#3B3027;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;line-height:1.45}
.wrap{max-width:960px;margin:0 auto;padding:14px}
.topbar{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;background:var(--card);border:1px solid var(--border);border-radius:10px;padding:12px 16px;margin-bottom:14px}
.brand h1{margin:0;font-size:18px;font-weight:700}
.brand .sub{font-size:12px;color:var(--muted)}
.pills{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.pill{font-size:12px;font-weight:600;padding:4px 10px;border-radius:999px;background:var(--head);border:1px solid var(--border)}
.pill.ok{background:var(--ok-bg);color:var(--ok);border-color:transparent}
.pill.warn{background:var(--warn-bg);color:var(--warn);border-color:transparent}
.pill.bad{background:var(--bad-bg);color:var(--bad);border-color:transparent}
.grid{display:grid;grid-template-columns:1fr;gap:14px}
@media(min-width:740px){.grid.two{grid-template-columns:1fr 1fr}}
.card{background:var(--card);border:1px solid var(--border);border-radius:10px;overflow:hidden;margin-bottom:14px}
.card-h{background:var(--head);border-bottom:1px solid var(--border);padding:10px 14px;font-weight:700;font-size:14px;display:flex;justify-content:space-between;align-items:center;gap:8px}
.card-b{padding:14px}
.axis-row{margin-bottom:12px}
.axis-row:last-child{margin-bottom:0}
.axis-meta{display:flex;justify-content:space-between;font-size:13px;margin-bottom:4px;gap:8px;flex-wrap:wrap}
.axis-name{font-weight:600}
.bar-wrap{position:relative;height:14px;background:var(--track);border:1px solid var(--border);border-radius:7px;overflow:hidden}
.bar-center{position:absolute;left:50%;top:0;bottom:0;width:2px;background:var(--muted);opacity:.45}
.bar-fill{position:absolute;top:0;bottom:0;background:var(--accent);transition:left .04s,width .04s}
.btn-grid{display:grid;grid-template-columns:repeat(8,1fr);gap:6px;margin-top:8px}
.btn-dot{text-align:center;font-size:11px;font-weight:600;padding:6px 2px;border-radius:6px;background:var(--track);border:1px solid var(--border);color:var(--muted)}
.btn-dot.on{background:var(--accent);color:var(--accent-fg);border-color:var(--accent)}
.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:10px}
button,.btn{cursor:pointer;background:var(--accent);color:var(--accent-fg);border:none;border-radius:7px;padding:8px 13px;font-size:13px;font-weight:600}
button.sec{background:var(--head);color:var(--text);border:1px solid var(--border)}
button:disabled{opacity:.5;cursor:not-allowed}
input[type=text],input[type=password],input[type=number],select{background:var(--bg);color:var(--text);border:1px solid var(--border);border-radius:6px;padding:6px 9px;font-size:13px}
input[type=range]{accent-color:var(--accent)}
table{width:100%;border-collapse:collapse;font-size:13px;table-layout:fixed}
th,td{padding:7px 8px;border-bottom:1px solid var(--border);text-align:left;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;user-select:text}
th{background:var(--head);font-weight:600}
.tbl-wrap{overflow-x:auto}
.boot-note{display:inline-flex;align-items:center;gap:6px;margin-top:4px;font-size:11px;font-weight:600;color:var(--ok);background:var(--ok-bg);padding:2px 8px;border-radius:999px}
.toggle-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
.chk{display:flex;align-items:center;gap:7px;font-size:13px;padding:6px 9px;background:var(--bg);border:1px solid var(--border);border-radius:6px}
.chk input{accent-color:var(--accent);width:16px;height:16px}
.note{font-size:12px;color:var(--muted);margin-top:6px}
.alert-box{background:var(--warn-bg);color:var(--warn);border:1px solid var(--border);border-radius:8px;padding:10px 12px;font-size:12px;margin-top:10px;display:none}
.prog{height:10px;background:var(--track);border-radius:5px;overflow:hidden;margin-top:8px;display:none}
.prog>div{height:100%;background:var(--accent);width:0%}
.mode-tabs{display:flex;flex-wrap:wrap;gap:6px;background:var(--bg);border:1px solid var(--border);border-radius:8px;padding:4px}
.mode-tab{flex:1;min-width:110px;text-align:center;background:transparent;color:var(--text);border:1px solid transparent;border-radius:6px;padding:8px 10px;font-size:13px;font-weight:600;cursor:pointer}
.mode-tab.active{background:var(--accent);color:var(--accent-fg);border-color:var(--accent)}
</style>
</head>
<body>
<div class="wrap">
  <div class="topbar">
    <div class="brand">
      <h1 id="unitTitle">HeavySim Cockpit Unit</h1>
      <div class="sub" id="unitSub">Connecting...</div>
      <div class="boot-note" id="bootReason" style="display:none"></div>
    </div>
    <div class="pills">
      <span class="pill" id="modePill">Mode: Excavator</span>
      <span class="pill" id="linkPill">Link: --</span>
      <span class="pill" id="battPill">Battery: --</span>
      <button class="sec" id="themeBtn" onclick="toggleTheme()">Dark Mode</button>
    </div>
  </div>

  <div class="card">
    <div class="card-h">
      <span>Vehicle Mode &amp; Stick Curve Profile</span>
      <span class="pill ok" id="modeBadge">Excavator</span>
    </div>
    <div class="card-b">
      <div class="mode-tabs" id="modeTabs">
        <button type="button" class="mode-tab active" id="mtab_0" onclick="selectProfile(0)">Excavator</button>
        <button type="button" class="mode-tab" id="mtab_1" onclick="selectProfile(1)">Bulldozer</button>
        <button type="button" class="mode-tab" id="mtab_2" onclick="selectProfile(2)">Wheel Loader</button>
      </div>
      <div class="row" style="justify-content:space-between;margin-top:10px;margin-bottom:0">
        <span class="note" id="modeDesc" style="margin-top:0;flex:1">Fine grading S-curve on gimbal axes and thumb rollers.</span>
        <button type="button" class="sec" onclick="resetProfile()">Reset Mode Defaults</button>
      </div>
      <div class="note" id="modeMsg"></div>
    </div>
  </div>

  <div class="card">
    <div class="card-h">
      <span>Live Controls &amp; Sensor Air-Gap Health</span>
      <span class="pill" id="magSummary">Checking sensors...</span>
    </div>
    <div class="card-b">
      <div id="axesBox"></div>
      <div class="alert-box" id="magHelpBox"></div>
      <div class="note" id="btnHint" style="margin-top:12px;font-weight:600">Live Buttons (lights up when pressed)</div>
      <div class="btn-grid" id="btnGrid"></div>
    </div>
  </div>

  <div class="grid two">
    <div class="card">
      <div class="card-h"><span>1-Click Guided Calibration</span><span class="pill" id="calBadge">Ready</span></div>
      <div class="card-b">
        <p class="note" style="margin-top:0" id="calHelp">Center all sticks and thumb rollers, then click Step 1.</p>
        <div class="row">
          <button onclick="calStep('center')">1. Capture Center</button>
          <button class="sec" onclick="calStep('start_range')">2. Record Full Range</button>
          <button onclick="calStep('save')" id="calSaveBtn" disabled>3. Save</button>
          <button class="sec" onclick="calStep('cancel')">Cancel</button>
        </div>
        <div id="calReadout" class="note"></div>
      </div>
    </div>

    <div class="card" id="presetCard">
      <div class="card-h"><span>Quick Control Presets</span></div>
      <div class="card-b">
        <p class="note" style="margin-top:0">Updates the <strong>active vehicle tab's stick curves</strong> (calibration stays intact). ISO: 3% DZ / 25% stick (4% DZ / 30% roller); SAE: 3% DZ / 20% stick (4% DZ / 25% roller) + Y inverted; Engcon: 2% DZ / 30% stick (45% roller S-curve).</p>
        <div class="row">
          <button class="sec" onclick="applyPreset(0)">ISO Standard</button>
          <button class="sec" onclick="applyPreset(1)">SAE Pattern</button>
          <button class="sec" onclick="applyPreset(2)">Engcon Tiltrotator</button>
        </div>
        <div class="note" id="presetMsg">Active preset: ISO Standard</div>
      </div>
    </div>
  </div>

  <div class="card">
    <div class="card-h"><span>Axis Tuning (Deadzone, S-Curve Softness &amp; Invert)</span><span class="pill" id="tuneModePill">Profile: Excavator</span></div>
    <div class="card-b">
      <p class="note" style="margin-top:0">Deadzone ignores tiny center wobble (0–25%). Higher S-Curve softens fine grading near center while keeping full speed at the stops (0–100%). Saved per Vehicle Mode.</p>
      <div class="tbl-wrap">
        <table>
          <thead><tr><th>Control</th><th>Deadzone (0–25%)</th><th>S-Curve (0–100%)</th><th>Invert</th><th>Raw Min / Ctr / Max</th></tr></thead>
          <tbody id="tuneBody"></tbody>
        </table>
      </div>
      <div class="row" style="margin-top:12px;margin-bottom:0">
        <button onclick="saveTuning()">Save Tuning</button>
        <span class="note" id="tuneMsg"></span>
      </div>
    </div>
  </div>

  <div class="card" id="pulseCard" style="display:none">
    <div class="card-h"><span>Side Console Pulse-on-Toggle (Latching Switch Adapter)</span></div>
    <div class="card-b">
      <p class="note" style="margin-top:0">Checked switches send a crisp momentary pulse each time you flip the toggle, so latching metal switches work cleanly in Dirt Town and FarmSim.</p>
      <div class="row">
        <label>Pulse Duration (20–250 ms): <input type="number" id="pulseMs" min="20" max="250" value="50" style="width:75px"></label>
        <button onclick="savePulse()">Save Switch Modes</button>
        <button class="sec" type="button" onclick="setAllPulse(true)">All Pulsed</button>
        <button class="sec" type="button" onclick="setAllPulse(false)">All Latching</button>
        <span class="note" id="pulseMsg"></span>
      </div>
      <div class="toggle-grid" id="pulseGrid"></div>
    </div>
  </div>

  <div class="grid two">
    <div class="card">
      <div class="card-h"><span>Connection, Power &amp; Wireless Pairing</span></div>
      <div class="card-b">
        <div class="row">
          <label style="width:100%">Connection Mode:<br>
            <select id="txMode" style="width:100%;margin-top:4px">
              <option value="0">Automatic (USB-C Wired when plugged in, else Wireless Dongle)</option>
              <option value="1">Wireless Dongle Only (ESP-NOW 250 Hz)</option>
              <option value="2">USB-C Wired Only</option>
              <option value="3">Bluetooth Gamepad Fallback (BLE)</option>
            </select>
          </label>
        </div>
        <div class="row">
          <label style="width:100%">Idle Sleep Timeout:<br>
            <select id="sleepMin" style="width:100%;margin-top:4px">
              <option value="5">5 minutes</option>
              <option value="15">15 minutes (Default)</option>
              <option value="30">30 minutes</option>
              <option value="0">Never sleep</option>
            </select>
          </label>
        </div>
        <div class="note" id="hubPowerNote" style="display:none;margin-top:0;margin-bottom:8px">(Side Console Hub is always USB-C wired &amp; awake)</div>
        <div class="row">
          <label style="flex:1">Home Wi-Fi Name (Optional):<br><input type="text" id="wifiSsid" style="width:100%;margin-top:4px" placeholder="Leave blank for hotspot only"></label>
          <label style="flex:1">Wi-Fi Password:<br><input type="password" id="wifiPass" style="width:100%;margin-top:4px" placeholder="Optional"></label>
        </div>
        <div class="row">
          <button onclick="saveSystem()">Save Settings</button>
          <button class="sec" onclick="startPair()">Pair Wireless Link</button>
          <button class="sec" onclick="clearPairing()">Clear Pairing</button>
        </div>
        <div class="note" id="sysMsg">To pair: put the Console Hub or USB Dongle into Pair mode for 60 s, then click Pair Wireless Link. (ESP-NOW 250 Hz active / 20 Hz idle; 300 ms failsafe.)</div>
        <div style="margin-top:10px;border-top:1px solid var(--border);padding-top:10px">
          <div class="row" style="justify-content:space-between;margin-bottom:6px">
            <strong style="font-size:13px">MAC Pairing &amp; Link Diagnostics</strong>
            <span class="pill" id="pairStatePill">Idle</span>
          </div>
          <div class="note" id="pairDiagMeta" style="margin-top:0;margin-bottom:6px">Loading MAC lock table...</div>
          <div class="tbl-wrap" id="pairTblWrap" style="display:none">
            <table>
              <colgroup><col style="width:24%"><col style="width:16%"><col style="width:32%"><col style="width:14%"><col style="width:14%"></colgroup>
              <thead><tr><th>Slot</th><th>Link</th><th>Locked MAC</th><th>RX / TO</th><th>Batt</th></tr></thead>
              <tbody id="pairBody"></tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-h"><span>1-Click Wireless Firmware Update</span></div>
      <div class="card-b">
        <p class="note" style="margin-top:0">Select a compiled <code>firmware.bin</code> file to update this unit wirelessly. Keep USB-C plugged in or battery &gt; 25%—it will reboot automatically when done.</p>
        <p class="note" style="margin-top:0;color:var(--warn)"><strong>Caution:</strong> Always flash the matching file (<code>unit_left.bin</code>, <code>unit_right.bin</code>, or <code>unit_console.bin</code>) for the connected unit.</p>
        <div class="row">
          <input type="file" id="otaFile" accept=".bin">
        </div>
        <div class="row" style="margin-bottom:0">
          <button onclick="uploadOta()">Upload &amp; Flash Firmware</button>
          <span class="note" id="otaMsg"></span>
        </div>
        <div class="prog" id="otaProg"><div id="otaBar"></div></div>
      </div>
    </div>
  </div>
</div>

<script>
const $=id=>document.getElementById(id);
const esc=s=>String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
let state=null, cfgLoaded=false, lastActiveProfile=-1, lastPairPoll=0;
const MODE_NAMES=['Excavator','Bulldozer','Wheel Loader'];
const MODE_DESCS=[
  'Excavator: Soft S-curve for fine grading (3% DZ / 25% gimbal / 35% roller S-curve).',
  'Bulldozer: Linear track steer on Left stick (4% DZ / 10% S-curve) and responsive blade on Right stick (2% DZ / 30% S-curve).',
  'Wheel Loader: Progressive steering on Left X (3% DZ / 45% S-curve), brisk drive on Left Y (4% DZ / 15%), balanced boom/bucket (3% DZ / 25%).'
];

function renderModeTabs(ap, unitId){
  const idx=(ap>=0 && ap<3)?ap:0;
  for(let p=0;p<3;p++){
    const el=$('mtab_'+p);
    if(el) el.classList.toggle('active', p===idx);
  }
  const name=MODE_NAMES[idx]||'Excavator';
  $('modePill').textContent='Mode: '+name;
  $('modeBadge').textContent=name;
  $('tuneModePill').textContent='Profile: '+name;
  let desc=MODE_DESCS[idx]||'';
  if(unitId===3) desc+=' (Switching mode on Console Hub syncs sticks & 7" Display wirelessly.)';
  $('modeDesc').textContent=desc;
}

function applyTheme(dark){
  document.body.classList.toggle('dark', !!dark);
  $('themeBtn').textContent = dark ? 'Warm Sand Light' : 'Warm Espresso Dark';
}
function toggleTheme(){
  const dark = !document.body.classList.contains('dark');
  applyTheme(dark);
  fetch('/api/theme?dark='+(dark?1:0),{method:'POST'}).catch(()=>{});
}

function renderStaticConfig(d){
  cfgLoaded = true;
  lastActiveProfile = (typeof d.active_profile === 'number') ? d.active_profile : 0;
  applyTheme(d.dark_mode);
  renderModeTabs(lastActiveProfile, d.unit_id);
  $('unitTitle').textContent = d.unit_name;
  $('unitSub').textContent = (d.is_hub ? 'Hub MAC: ' : 'Unit MAC: ')+d.mac+' | AP: '+(d.ap_ip||'heavysim.local')+(d.is_hub ? '' : (' | Paired Hub: '+(d.dongle_mac || 'Not paired')));
  const br=$('bootReason');
  if(d.boot_reason){
    br.style.display='inline-flex';
    br.textContent='Setup Trigger: '+d.boot_reason;
  } else {
    br.style.display='none';
  }
  if(d.unit_id === 3){
    $('pulseCard').style.display='block';
    $('presetCard').style.display='none';
    $('calHelp').textContent='Set both Side Console levers (or all 3 if expanded) to midpoint and click 1. Capture Center, then click 2. Record Full Range and sweep each lever from full-back to full-forward.';
    $('btnHint').textContent='Live Buttons (B1–B11 Physical Switches, B12–B17 Encoders 1 & 2, B18–B29 7" Touchscreen)';
  } else {
    $('pulseCard').style.display='none';
    $('presetCard').style.display='block';
    $('calHelp').textContent='Leave sticks and thumb rollers centered and click 1. Capture Center, then click 2. Record Full Range and push every axis to full physical stops.';
    $('btnHint').textContent='Live Buttons (B1–B3 Thumb, B4 Index Trigger, B5–B8 with Pinky Shift held)';
  }

  const tb=$('tuneBody'); tb.innerHTML='';
  d.axes.forEach((ax,i)=>{
    if(d.unit_id===3 && i>=3) return;
    const tr=document.createElement('tr');
    tr.innerHTML=`<td title="${esc(ax.label)}">${esc(ax.label)}</td>
      <td><input type="number" min="0" max="25" id="dz_${i}" value="${ax.dz}" style="width:60px"></td>
      <td><input type="number" min="0" max="100" id="ex_${i}" value="${ax.expo}" style="width:65px"></td>
      <td><input type="checkbox" id="inv_${i}" ${ax.inv?'checked':''}></td>
      <td style="font-size:12px;color:var(--muted)" id="rng_${i}" title="${ax.min} / ${ax.ctr} / ${ax.max}">${ax.min} / ${ax.ctr} / ${ax.max}</td>`;
    tb.appendChild(tr);
  });

  if(d.unit_id === 3){
    const pg=$('pulseGrid'); pg.innerHTML='';
    $('pulseMs').value = d.pulse_ms || 50;
    const swLabels=['B1 Master Guard','B2 Start Button','B3 E-Stop','B4 Lights','B5 3-Way Up','B6 3-Way Down','B7 Quick Coupler','B8 Ign Aux','B9 Exp 1','B10 Exp 2','B11 Exp 3'];
    for(let i=0;i<11;i++){
      const chk=((d.pulse_mask>>i)&1)===1;
      const lbl=document.createElement('label');
      lbl.className='chk';
      lbl.innerHTML=`<input type="checkbox" id="pm_${i}" ${chk?'checked':''}> ${esc(swLabels[i])}`;
      pg.appendChild(lbl);
    }
  }

  $('txMode').value = String(d.tx_mode);
  $('sleepMin').value = String(d.sleep_min);
  const isHub = (d.unit_id === 3);
  $('txMode').disabled = isHub;
  $('sleepMin').disabled = isHub;
  $('txMode').title = isHub ? 'Side Console Hub is always USB-C wired & awake' : '';
  $('sleepMin').title = isHub ? 'Side Console Hub is always USB-C wired & awake' : '';
  if($('hubPowerNote')) $('hubPowerNote').style.display = isHub ? 'block' : 'none';
  $('wifiSsid').value = d.wifi_ssid || '';
  const pNames=['ISO Standard','SAE Pattern','Engcon Tiltrotator'];
  $('presetMsg').textContent = 'Active preset: '+(pNames[d.preset]||'Custom');
}

function updateLive(d){
  state=d;
  const ap=(typeof d.active_profile === 'number') ? d.active_profile : 0;
  if(!cfgLoaded || ap !== lastActiveProfile) renderStaticConfig(d);

  $('linkPill').textContent = d.link_text;
  $('linkPill').className = 'pill '+(d.link_ok?'ok':'warn');
  $('battPill').textContent = d.usb_pwr ? 'USB-C Powered' : `Battery: ${d.batt_pct}% (${d.batt_mv} mV)`;
  $('battPill').className = 'pill '+(d.usb_pwr || d.batt_pct>25 ? 'ok' : 'bad');

  const ab=$('axesBox');
  if(ab.children.length===0){
    d.axes.forEach((ax,i)=>{
      if(d.unit_id===3 && i>=3) return;
      const div=document.createElement('div');
      div.className='axis-row';
      div.innerHTML=`<div class="axis-meta"><span class="axis-name">${ax.label}</span>
        <span id="axv_${i}">--</span></div>
        <div class="bar-wrap"><div class="bar-center"></div><div class="bar-fill" id="axb_${i}"></div></div>`;
      ab.appendChild(div);
    });
  }

  let anyWarn=false;
  const warnNotes=[];
  d.axes.forEach((ax,i)=>{
    if(d.unit_id===3 && i>=3) return;
    const rawPct=Math.round((ax.val/32767)*100);
    const pct=Math.max(-100,Math.min(100,rawPct));
    const magBadge = (d.unit_id!==3) ? ` | Air-Gap: ${ax.mag_text} — ${ax.mag_pct}%` : '';
    if(d.unit_id!==3 && ax.mag_warn){
      anyWarn=true;
      warnNotes.push(`${ax.label}: ${ax.mag_text}`);
    }
    const rawRange = (d.unit_id===3) ? '12-bit' : '14-bit';
    $('axv_'+i).textContent = `${pct>0?'+':''}${pct}% (${rawRange} raw ${ax.raw})${magBadge}`;
    const b=$('axb_'+i);
    if(pct>=0){ b.style.left='50%'; b.style.width=(pct/2)+'%'; }
    else { b.style.left=(50+pct/2)+'%'; b.style.width=(-pct/2)+'%'; }
    if($('rng_'+i)) $('rng_'+i).textContent = `${ax.min} / ${ax.ctr} / ${ax.max}`;
  });

  const mhb=$('magHelpBox');
  if(d.unit_id===3){
    $('magSummary').textContent='Analog Levers & Encoders Active';
    $('magSummary').className='pill ok';
    mhb.style.display='none';
  } else {
    $('magSummary').textContent = anyWarn ? 'Check Magnet Air-Gap' : 'All 4 Sensors Optimal (0.5–1.8 mm)';
    $('magSummary').className = 'pill '+(anyWarn?'warn':'ok');
    if(anyWarn){
      mhb.style.display='block';
      mhb.innerHTML='<strong>Air-Gap Action Needed ('+warnNotes.join('; ')+'):</strong> Target <strong>1.2 mm</strong> gap using non-ferrous M2.5 screws. <em>Field Weak:</em> move pod 0.3–0.5 mm closer. <em>Field Strong:</em> add a 0.3–0.5 mm paper/plastic shim. <em>No Magnet / Not Connected:</em> check 5-pin JST-GH cable &amp; confirm a <strong>diametric</strong> 6×2.5 mm N52 magnet.';
    } else {
      mhb.style.display='none';
    }
  }

  const bg=$('btnGrid');
  const btnCnt=(d.unit_id===3)?29:8;
  if(bg.children.length!==btnCnt){
    bg.innerHTML='';
    for(let i=0;i<btnCnt;i++){
      const el=document.createElement('div');
      el.className='btn-dot'; el.id='bd_'+i; el.textContent='B'+(i+1);
      bg.appendChild(el);
    }
  }
  for(let i=0;i<btnCnt;i++){
    const on=((d.buttons>>i)&1)===1;
    $('bd_'+i).classList.toggle('on', on);
  }

  $('calSaveBtn').disabled = !d.cal_active;
  $('calBadge').textContent = d.cal_active ? 'Recording Range...' : 'Ready';
  $('calBadge').className = 'pill '+(d.cal_active ? 'warn' : 'ok');

  const pPill=$('pairStatePill');
  if(d.pairing_active){
    pPill.textContent='Pairing ('+(d.pairing_rem_s||0)+'s)';
    pPill.className='pill warn';
  } else {
    pPill.textContent=d.is_hub ? 'Hub MAC Lock' : (d.dongle_mac ? 'Paired' : 'Unpaired');
    pPill.className='pill '+((d.is_hub || d.dongle_mac) ? 'ok' : 'warn');
  }
  const now=Date.now();
  if(now-lastPairPoll>=900){
    lastPairPoll=now;
    pollPairing();
  }
}

async function pollPairing(){
  try{
    const r=await fetch('/api/pairing');
    if(!r.ok) return;
    const p=await r.json();
    const blk=p.rejected_foreign||0;
    if(p.is_hub){
      $('pairDiagMeta').textContent=`Own MAC: ${p.mac} | Foreign packets blocked: ${blk}`;
      $('pairTblWrap').style.display='block';
      const pb=$('pairBody');
      pb.innerHTML='';
      (p.slots||[]).forEach(s=>{
        const tr=document.createElement('tr');
        const linkTxt=s.local?'LOCAL':(s.online?'ONLINE':'OFFLINE');
        const macTxt=s.local?p.mac:(s.mac||'UNPAIRED');
        const rxTxt=s.local?'--':`${s.rx_count}/${s.timeout_count}`;
        const battTxt=s.local?'USB':(s.unit_id===4?'USB':(s.online?(s.batt_pct+'%'):'--'));
        tr.innerHTML=`<td title="${esc(s.name)}">${esc(s.name)}</td>
          <td title="${linkTxt}">${linkTxt}</td>
          <td title="${esc(macTxt)}">${esc(macTxt)}</td>
          <td title="RX / Timeouts: ${rxTxt}">${rxTxt}</td>
          <td title="${battTxt}">${battTxt}</td>`;
        pb.appendChild(tr);
      });
    } else {
      $('pairTblWrap').style.display='none';
      $('pairDiagMeta').textContent=`Unit MAC: ${p.mac} | Paired Hub/Dongle: ${p.dongle_mac||'Unpaired (accepts any until paired)'} | Foreign cmds blocked: ${blk}`;
    }
  }catch(e){}
}

async function poll(){
  try{
    const r=await fetch('/api/status');
    if(r.ok) updateLive(await r.json());
  }catch(e){}
  setTimeout(poll, 120);
}

async function postForm(url, body){
  const opts={method:'POST'};
  if(body) opts.body=body;
  const r=await fetch(url, opts);
  let j={};
  try{ j=await r.json(); }catch(e){}
  if(!r.ok && !j.msg) j.msg='Request failed (HTTP '+r.status+').';
  return {ok:r.ok, data:j};
}

async function calStep(step){
  const res=await postForm('/api/calibrate?step='+encodeURIComponent(step));
  $('calReadout').textContent = res.data.msg || '';
  if(res.ok && step==='save') cfgLoaded=false;
}

async function selectProfile(p){
  const res=await postForm('/api/profile?profile='+p);
  $('modeMsg').textContent=res.data.msg||'';
  if(res.ok) cfgLoaded=false;
}
async function resetProfile(){
  const p=(state && typeof state.active_profile==='number')?state.active_profile:0;
  const res=await postForm('/api/profile?profile='+p+'&reset=1');
  $('modeMsg').textContent=res.data.msg||'';
  if(res.ok) cfgLoaded=false;
}

async function applyPreset(id){
  const res=await postForm('/api/preset?id='+id);
  $('presetMsg').textContent=res.data.msg||'';
  if(res.ok) cfgLoaded=false;
}

async function saveTuning(){
  const body=new URLSearchParams();
  const ap=(lastActiveProfile>=0 && lastActiveProfile<3)?lastActiveProfile:0;
  body.append('profile', String(ap));
  const cnt=(state && state.unit_id===3)?3:4;
  for(let i=0;i<cnt;i++){
    body.append('dz'+i, $('dz_'+i).value);
    body.append('ex'+i, $('ex_'+i).value);
    body.append('inv'+i, $('inv_'+i).checked?'1':'0');
  }
  const res=await postForm('/api/tuning', body);
  $('tuneMsg').textContent=res.data.msg||'';
  if(res.ok) cfgLoaded=false;
}

function setAllPulse(on){
  for(let i=0;i<16;i++) if($('pm_'+i)) $('pm_'+i).checked=on;
}
async function savePulse(){
  let mask=0;
  for(let i=0;i<16;i++) if($('pm_'+i) && $('pm_'+i).checked) mask|=(1<<i);
  const body=new URLSearchParams({mask:String(mask),ms:$('pulseMs').value});
  const res=await postForm('/api/pulse', body);
  $('pulseMsg').textContent=res.data.msg||'';
}

async function saveSystem(){
  const body=new URLSearchParams({
    tx:$('txMode').value,
    sleep:$('sleepMin').value,
    ssid:$('wifiSsid').value,
    pass:$('wifiPass').value
  });
  const res=await postForm('/api/system', body);
  $('sysMsg').textContent=res.data.msg||'';
}

async function startPair(){
  const res=await postForm('/api/pair');
  $('sysMsg').textContent=res.data.msg||'';
  lastPairPoll=0;
}

async function clearPairing(){
  const res=await postForm('/api/unpair');
  $('sysMsg').textContent=res.data.msg||'';
  cfgLoaded=false;
  lastPairPoll=0;
}

function uploadOta(){
  const f=$('otaFile').files[0];
  if(!f){ $('otaMsg').textContent='Choose a .bin file first.'; return; }
  const fd=new FormData(); fd.append('update', f);
  const xhr=new XMLHttpRequest();
  $('otaProg').style.display='block';
  xhr.upload.onprogress=e=>{
    if(e.lengthComputable) $('otaBar').style.width=Math.round((e.loaded/e.total)*100)+'%';
  };
  xhr.onload=()=>{
    $('otaMsg').textContent = xhr.status===200 ? 'Update complete! Rebooting...' : ('Failed: '+xhr.responseText);
  };
  xhr.onerror=()=>{ $('otaMsg').textContent='Upload error.'; };
  xhr.open('POST','/update');
  xhr.send(fd);
}

poll();
</script>
</body>
</html>
)rawliteral";
