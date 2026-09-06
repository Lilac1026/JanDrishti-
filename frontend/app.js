// const API = "";
// let mode="text", recorder=null, chunks=[], recording=false, start=0, timer=null, map=null, locationMap=null, locationMarker=null, markers=[], selectedImage=null, trackingTimer=null, lastTrackedStatus=null;
// const $=id=>document.getElementById(id);
// const esc=v=>String(v??"").replace(/[&<>'"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;","\"":"&quot;"}[c]));
// const toast=msg=>{const t=$("toast");if(!t)return;t.textContent=msg;t.classList.add("show");setTimeout(()=>t.classList.remove("show"),3200)};
// function scoreColor(s){return s>=60?"#ff647b":s>=30?"#f4a55f":"#48d7b4"}

// // ---------- input mode ----------
// document.querySelectorAll(".tab").forEach(button=>button.onclick=()=>{
//   document.querySelectorAll(".tab").forEach(x=>x.classList.remove("active")); button.classList.add("active"); mode=button.dataset.mode;
//   $("text-mode").classList.toggle("hide",mode!=="text"); $("voice-mode").classList.toggle("hide",mode!=="voice"); $("image-mode").classList.toggle("hide",mode!=="image");
//   $("f-text").required=mode==="text";
// });

// // ---------- location: citizen never types coordinates ----------
// function setLocation(lat,lon,label){
//   $("f-lat").value=Number(lat).toFixed(6); $("f-lon").value=Number(lon).toFixed(6);
//   if(label) $("location-label").textContent=label;
//   if(locationMarker) locationMarker.setLatLng([lat,lon]); else locationMarker=L.marker([lat,lon]).addTo(locationMap);
//   locationMarker.bindPopup("Complaint location");
// }
// async function reverseGeocode(lat,lon){
//   try{
//     const r=await fetch(`${API}/api/location/reverse?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}`); if(!r.ok)throw Error();
//     const d=await r.json(); $("f-district").value=d.district||"Auto-detected area"; $("f-ward").value=d.ward_block||""; $("location-label").textContent=d.label||"Location selected";
//   }catch(_){$("location-label").textContent=`Location selected · ${Number(lat).toFixed(5)}, ${Number(lon).toFixed(5)}`; if(!$("f-district").value)$("f-district").value="Auto-detected area";}
// }
// function initLocation(){
//   const lat=Number($("f-lat").value)||22.9734, lon=Number($("f-lon").value)||78.6569;
//   locationMap=L.map("location-map",{scrollWheelZoom:true}).setView([lat,lon],13);
//   L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",{maxZoom:19,attribution:"&copy; OpenStreetMap contributors"}).addTo(locationMap);
//   locationMap.on("click",e=>{setLocation(e.latlng.lat,e.latlng.lng,"Location selected");reverseGeocode(e.latlng.lat,e.latlng.lng)});
//   setLocation(lat,lon,"Choose the problem location");
//   const use=$("use-location"); if(use)use.onclick=()=>{
//     if(!navigator.geolocation){toast("Location services are not available in this browser.");return}
//     use.disabled=true; use.textContent="Locating…";
//     navigator.geolocation.getCurrentPosition(async p=>{setLocation(p.coords.latitude,p.coords.longitude,"Current location detected");locationMap.setView([p.coords.latitude,p.coords.longitude],16);await reverseGeocode(p.coords.latitude,p.coords.longitude);use.disabled=false;use.textContent="Use my location"},()=>{toast("Could not access your location. Tap the map instead.");use.disabled=false;use.textContent="Use my location"},{enableHighAccuracy:true,timeout:10000});
//   };
//   setTimeout(()=>locationMap.invalidateSize(),100);
// }

// // ---------- voice ----------
// $("mic").onclick=async()=>{
//   if(recording){recorder.stop();return}
//   try{
//     const stream=await navigator.mediaDevices.getUserMedia({audio:true}); chunks=[]; recorder=new MediaRecorder(stream);
//     recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
//     recorder.onstop=()=>{stream.getTracks().forEach(t=>t.stop());recording=false;$("mic").classList.remove("recording");$("record-state").textContent="Recording ready — submit when ready";clearInterval(timer);$("record-time").textContent="Ready"};
//     recorder.start();recording=true;$("mic").classList.add("recording");$("record-state").textContent="Recording… tap to stop";start=Date.now();
//     timer=setInterval(()=>{const s=Math.floor((Date.now()-start)/1000);$("record-time").textContent=`${String(Math.floor(s/60)).padStart(2,"0")}:${String(s%60).padStart(2,"0")}`},500);
//   }catch(_){toast("Microphone permission was denied.")}
// };
// async function submitVoice(common){if(!chunks.length)throw Error("Please record a voice complaint first.");const blob=new Blob(chunks,{type:recorder?.mimeType||"audio/webm"});const fd=new FormData();fd.append("file",blob,"complaint.webm");Object.entries(common).forEach(([k,v])=>fd.append(k,v??""));fd.append("transcript_fallback",$("fallback").value||"");return postForm("/api/ingest/voice",fd)}

// // ---------- image ----------
// $("image-file").onchange=()=>{selectedImage=$("image-file").files?.[0]||null;const p=$("image-preview"),img=$("image-preview-img");if(selectedImage){img.src=URL.createObjectURL(selectedImage);p.classList.remove("hide")}else p.classList.add("hide")};
// async function submitImage(common){if(!selectedImage)throw Error("Please choose an image first.");const fd=new FormData();fd.append("file",selectedImage,selectedImage.name);Object.entries(common).forEach(([k,v])=>fd.append(k,v??""));fd.append("hint",$("image-hint")?.value||"");return postForm("/api/ingest/image",fd)}
// async function postForm(path,body){const r=await fetch(API+path,{method:"POST",body});if(!r.ok){let m="Request failed.";try{m=(await r.json()).detail||m}catch(_){}throw Error(m)}return r.json()}

// // ---------- submit ----------
// $("report-form").onsubmit=async e=>{
//   e.preventDefault();const output=$("form-status"),button=$("submit");output.classList.remove("hide");output.textContent="Processing your complaint…";button.disabled=true;
//   try{
//     if(!$("f-lat").value||!$("f-lon").value)throw Error("Please select the problem location on the map or use your current location.");
//     const common={district:$("f-district").value||"Auto-detected area",ward_block:$("f-ward").value||"",lat:$("f-lat").value,lon:$("f-lon").value,client_phone:$("f-phone").value||"",client_email:$("f-email").value||"",language:mode==="text"?$("f-language").value:$("v-language").value};
//     let data;
//     if(mode==="text"){
//       const r=await fetch(API+"/api/ingest/text",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...common,text:$("f-text").value})});if(!r.ok){let m="Complaint submission failed.";try{m=(await r.json()).detail||m}catch(_){}throw Error(m)}data=await r.json();
//     }else if(mode==="voice")data=await submitVoice(common);else data=await submitImage(common);
//     const c=data.complaint; $("tracking-id").value=c.tracking_id;
//     output.innerHTML=`<b>Complaint received.</b><br>Tracking ID: <b>${esc(c.tracking_id)}</b><br>Location: ${esc(c.district)}${c.ward_block?" · "+esc(c.ward_block):""}<br>Category: ${esc(c.category)} · Priority: <b>${esc(c.priority)}</b> · PNI: <b>${c.pni_score}</b>`;
//     if(c.image_url)output.innerHTML+=`<br><a href="${esc(c.image_url)}" target="_blank">View uploaded evidence →</a>`;
//     toast("Complaint submitted successfully");chunks=[];selectedImage=null;if($("image-file"))$("image-file").value="";$("image-preview")?.classList.add("hide");refreshMap();
//   }catch(error){console.error(error);output.innerHTML=`<span style="color:#ff647b">${esc(error.message||"Submission failed")}</span>`}finally{button.disabled=false}
// };

// // ---------- citizen tracking + notifications + verification ----------
// async function track(silent=false){
//   const id=$("tracking-id").value.trim().toUpperCase();if(!id)return;const box=$("tracking-result");if(!silent)box.innerHTML="<p style='color:#8da3b3'>Checking…</p>";
//   try{
//     const r=await fetch(API+"/api/track/"+encodeURIComponent(id),{cache:"no-store"});if(!r.ok)throw Error("Tracking ID not found.");const d=await r.json();
//     if(lastTrackedStatus&&lastTrackedStatus!==d.status){const msg=`Complaint ${d.tracking_id} is now ${d.status}.`;toast(msg);if("Notification" in window&&Notification.permission==="granted")new Notification("JanDrishti status update",{body:msg});}
//     lastTrackedStatus=d.status;
//     const updates=(d.updates||[]).map(u=>`<div class="timeline-item"><b>${esc(u.status.toUpperCase())}</b><p>${esc(u.message)}</p><time>${new Date(u.timestamp).toLocaleString()}</time></div>`).join("");
//     const verify=d.status==="resolved"&&d.citizen_verification==="pending"?`<div class="verification"><b>Is the problem actually fixed?</b><p>The complaint was marked resolved. Your confirmation helps keep civic action accountable.</p><div><button onclick="verifyResolution(true)">✓ Yes, fixed</button><button onclick="verifyResolution(false)">✕ No, still present</button></div></div>`:"";
//     box.innerHTML=`<div class="tracking-card"><div class="tracking-head"><div><span class="kicker">${esc(d.category)}</span><h3>${esc(d.district)}${d.ward_block?" · "+esc(d.ward_block):""}</h3><p style="color:#8da3b3">${esc(d.summary)}</p></div><span class="status-pill">${esc(d.status)}</span></div><p style="font-size:11px;color:#8da3b3"><b>PNI:</b> ${d.pni_score} · <b>Priority:</b> ${esc(d.priority)} · <b>Community loop:</b> ${d.reopened_count||0} reopenings</p>${d.resolution_note?`<div class="result"><b>Resolution note:</b> ${esc(d.resolution_note)}</div>`:""}${d.resolution_evidence_url?`<p><a href="${esc(d.resolution_evidence_url)}" target="_blank">View resolution evidence →</a></p>`:""}${verify}<div class="timeline">${updates||"<p>No updates yet.</p>"}</div></div>`;
//   }catch(error){if(!silent)box.innerHTML=`<p style="color:#ff647b">${esc(error.message)}</p>`}
// }
// window.verifyResolution=async fixed=>{const id=$("tracking-id").value.trim().toUpperCase();const feedback=prompt(fixed?"Optional feedback about the repair:":"Tell the civic team what is still wrong:")||"";try{const r=await fetch(API+"/api/track/"+encodeURIComponent(id)+"/verify",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({fixed,feedback})});if(!r.ok)throw Error((await r.json()).detail||"Verification failed");toast(fixed?"Thanks — resolution verified.":"Thanks — complaint reopened.");lastTrackedStatus=null;track()}catch(e){toast(e.message)}};
// $("track-btn").onclick=()=>{lastTrackedStatus=null;track();if("Notification" in window&&Notification.permission==="default")Notification.requestPermission().catch(()=>{})};
// $("tracking-id").onkeydown=e=>{if(e.key==="Enter")$("track-btn").click()};
// setInterval(()=>{if($("tracking-id").value.trim())track(true)},15000);

// // ---------- public need map ----------
// async function refreshMap(){try{const r=await fetch(API+"/api/dashboard/hotspots",{cache:"no-store"});if(!r.ok)throw Error();const hs=await r.json();markers.forEach(x=>map.removeLayer(x));markers=[];const bounds=[];hs.forEach(h=>{const lat=Number(h.lat),lon=Number(h.lon);if(!Number.isFinite(lat)||!Number.isFinite(lon))return;const color=scoreColor(Number(h.pni_score)||0),m=L.circleMarker([lat,lon],{radius:7+Math.sqrt(Number(h.complaint_count)||1)*2.5,color,fillColor:color,fillOpacity:.45,weight:2}).addTo(map);const statuses=Object.entries(h.status_counts||{}).map(([s,n])=>`${esc(s)}: ${n}`).join(" · ");m.bindPopup(`<div style="min-width:230px"><b>${esc(h.district)}</b>${h.ward_block?`<br><small>${esc(h.ward_block)}</small>`:""}<hr><b>${h.complaint_count}</b> reports · PNI ${h.pni_score}<br>Community signal: <b>${esc(h.community_signal)}</b><br>Top issue: ${esc(h.top_category)}<br>Statuses: ${statuses||"—"}${h.recurring?`<p style="color:#f4a55f"><b>↻ Recurring problem</b> · ${h.reopened_count} reopenings / ${h.resolution_cycles} resolution cycles</p>`:""}</div>`);markers.push(m);bounds.push([lat,lon])});if(bounds.length===1)map.setView(bounds[0],14);else if(bounds.length>1)map.fitBounds(bounds,{padding:[30,30],maxZoom:13});map.invalidateSize()}catch(e){console.warn("Map refresh failed",e)}}

// // ---------- init ----------
// map=L.map("map",{scrollWheelZoom:true}).setView([22.9734,78.6569],5);L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",{maxZoom:19,attribution:"&copy; OpenStreetMap contributors"}).addTo(map);setTimeout(()=>map.invalidateSize(),100);refreshMap();setInterval(refreshMap,20000);
// if($("location-map"))initLocation();


const API = "";
let mode="text", recorder=null, chunks=[], recording=false, start=0, timer=null, map=null, locationMap=null, locationMarker=null, markers=[], selectedImage=null, trackingTimer=null, lastTrackedStatus=null;
const $=id=>document.getElementById(id);
const esc=v=>String(v??"").replace(/[&<>'"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;","\"":"&quot;"}[c]));
const toast=msg=>{const t=$("toast");if(!t)return;t.textContent=msg;t.classList.add("show");setTimeout(()=>t.classList.remove("show"),3200)};
function scoreColor(s){return s>=60?"#C98F8F":s>=30?"#C9A96E":"#A8C3A0"}

// ---------- input mode ----------
document.querySelectorAll(".tab").forEach(button=>button.onclick=()=>{
  document.querySelectorAll(".tab").forEach(x=>x.classList.remove("active")); button.classList.add("active"); mode=button.dataset.mode;
  $("text-mode").classList.toggle("hide",mode!=="text"); $("voice-mode").classList.toggle("hide",mode!=="voice"); $("image-mode").classList.toggle("hide",mode!=="image");
  $("f-text").required=mode==="text";
});

// ---------- location: citizen never types coordinates ----------
function setLocation(lat,lon,label){
  $("f-lat").value=Number(lat).toFixed(6); $("f-lon").value=Number(lon).toFixed(6);
  if(label) $("location-label").textContent=label;
  if(locationMarker) locationMarker.setLatLng([lat,lon]); else locationMarker=L.marker([lat,lon]).addTo(locationMap);
  locationMarker.bindPopup("Complaint location");
}
async function reverseGeocode(lat,lon){
  try{
    const r=await fetch(`${API}/api/location/reverse?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}`); if(!r.ok)throw Error();
    const d=await r.json(); $("f-district").value=d.district||"Auto-detected area"; $("f-ward").value=d.ward_block||""; $("location-label").textContent=d.label||"Location selected";
  }catch(_){$("location-label").textContent=`Location selected · ${Number(lat).toFixed(5)}, ${Number(lon).toFixed(5)}`; if(!$("f-district").value)$("f-district").value="Auto-detected area";}
}
function initLocation(){
  const lat=Number($("f-lat").value)||22.9734, lon=Number($("f-lon").value)||78.6569;
  locationMap=L.map("location-map",{scrollWheelZoom:true}).setView([lat,lon],13);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",{maxZoom:19,attribution:"&copy; OpenStreetMap contributors"}).addTo(locationMap);
  locationMap.on("click",e=>{setLocation(e.latlng.lat,e.latlng.lng,"Location selected");reverseGeocode(e.latlng.lat,e.latlng.lng)});
  setLocation(lat,lon,"Choose the problem location");
  const use=$("use-location"); if(use)use.onclick=()=>{
    if(!navigator.geolocation){toast("Location services are not available in this browser.");return}
    use.disabled=true; use.textContent="Locating…";
    navigator.geolocation.getCurrentPosition(async p=>{setLocation(p.coords.latitude,p.coords.longitude,"Current location detected");locationMap.setView([p.coords.latitude,p.coords.longitude],16);await reverseGeocode(p.coords.latitude,p.coords.longitude);use.disabled=false;use.textContent="Use my location"},()=>{toast("Could not access your location. Tap the map instead.");use.disabled=false;use.textContent="Use my location"},{enableHighAccuracy:true,timeout:10000});
  };
  setTimeout(()=>locationMap.invalidateSize(),100);
}

// ---------- voice ----------
$("mic").onclick=async()=>{
  if(recording){recorder.stop();return}
  try{
    const stream=await navigator.mediaDevices.getUserMedia({audio:true}); chunks=[]; recorder=new MediaRecorder(stream);
    recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
    recorder.onstop=()=>{stream.getTracks().forEach(t=>t.stop());recording=false;$("mic").classList.remove("recording");$("record-state").textContent="Recording ready — submit when ready";clearInterval(timer);$("record-time").textContent="Ready"};
    recorder.start();recording=true;$("mic").classList.add("recording");$("record-state").textContent="Recording… tap to stop";start=Date.now();
    timer=setInterval(()=>{const s=Math.floor((Date.now()-start)/1000);$("record-time").textContent=`${String(Math.floor(s/60)).padStart(2,"0")}:${String(s%60).padStart(2,"0")}`},500);
  }catch(_){toast("Microphone permission was denied.")}
};
async function submitVoice(common){if(!chunks.length)throw Error("Please record a voice complaint first.");const blob=new Blob(chunks,{type:recorder?.mimeType||"audio/webm"});const fd=new FormData();fd.append("file",blob,"complaint.webm");Object.entries(common).forEach(([k,v])=>fd.append(k,v??""));fd.append("transcript_fallback",$("fallback").value||"");return postForm("/api/ingest/voice",fd)}

// ---------- image ----------
$("image-file").onchange=()=>{selectedImage=$("image-file").files?.[0]||null;const p=$("image-preview"),img=$("image-preview-img");if(selectedImage){img.src=URL.createObjectURL(selectedImage);p.classList.remove("hide")}else p.classList.add("hide")};
async function submitImage(common){if(!selectedImage)throw Error("Please choose an image first.");const fd=new FormData();fd.append("file",selectedImage,selectedImage.name);Object.entries(common).forEach(([k,v])=>fd.append(k,v??""));fd.append("hint",$("image-hint")?.value||"");return postForm("/api/ingest/image",fd)}
async function postForm(path,body){const r=await fetch(API+path,{method:"POST",body});if(!r.ok){let m="Request failed.";try{m=(await r.json()).detail||m}catch(_){}throw Error(m)}return r.json()}

// ---------- submit ----------
$("report-form").onsubmit=async e=>{
  e.preventDefault();const output=$("form-status"),button=$("submit");output.classList.remove("hide");output.textContent="Processing your complaint…";button.disabled=true;
  try{
    if(!$("f-lat").value||!$("f-lon").value)throw Error("Please select the problem location on the map or use your current location.");
    const common={district:$("f-district").value||"Auto-detected area",ward_block:$("f-ward").value||"",lat:$("f-lat").value,lon:$("f-lon").value,client_phone:$("f-phone").value||"",client_email:$("f-email").value||"",language:mode==="text"?$("f-language").value:$("v-language").value};
    let data;
    if(mode==="text"){
      const r=await fetch(API+"/api/ingest/text",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...common,text:$("f-text").value})});if(!r.ok){let m="Complaint submission failed.";try{m=(await r.json()).detail||m}catch(_){}throw Error(m)}data=await r.json();
    }else if(mode==="voice")data=await submitVoice(common);else data=await submitImage(common);
    const c=data.complaint; $("tracking-id").value=c.tracking_id;
    output.innerHTML=`<b>Complaint received.</b><br>Tracking ID: <b>${esc(c.tracking_id)}</b><br>Location: ${esc(c.district)}${c.ward_block?" · "+esc(c.ward_block):""}<br>Category: ${esc(c.category)} · Priority: <b>${esc(c.priority)}</b> · PNI: <b>${c.pni_score}</b>`;
    if(c.image_url)output.innerHTML+=`<br><a href="${esc(c.image_url)}" target="_blank">View uploaded evidence →</a>`;
    toast("Complaint submitted successfully");chunks=[];selectedImage=null;if($("image-file"))$("image-file").value="";$("image-preview")?.classList.add("hide");refreshMap();
  }catch(error){console.error(error);output.innerHTML=`<span style="color:#C98F8F">${esc(error.message||"Submission failed")}</span>`}finally{button.disabled=false}
};

// ---------- citizen tracking + notifications + verification ----------
async function track(silent=false){
  const id=$("tracking-id").value.trim().toUpperCase();if(!id)return;const box=$("tracking-result");if(!silent)box.innerHTML="<p style='color:#9EAA9B'>Checking…</p>";
  try{
    const r=await fetch(API+"/api/track/"+encodeURIComponent(id),{cache:"no-store"});if(!r.ok)throw Error("Tracking ID not found.");const d=await r.json();
    if(lastTrackedStatus&&lastTrackedStatus!==d.status){const msg=`Complaint ${d.tracking_id} is now ${d.status}.`;toast(msg);if("Notification" in window&&Notification.permission==="granted")new Notification("JanDrishti status update",{body:msg});}
    lastTrackedStatus=d.status;
    const updates=(d.updates||[]).map(u=>`<div class="timeline-item"><b>${esc(u.status.toUpperCase())}</b><p>${esc(u.message)}</p><time>${new Date(u.timestamp).toLocaleString()}</time></div>`).join("");
    const verify=d.status==="resolved"&&d.citizen_verification==="pending"?`<div class="verification"><b>Is the problem actually fixed?</b><p>The complaint was marked resolved. Your confirmation helps keep civic action accountable.</p><div><button onclick="verifyResolution(true)">✓ Yes, fixed</button><button onclick="verifyResolution(false)">✕ No, still present</button></div></div>`:"";
    box.innerHTML=`<div class="tracking-card"><div class="tracking-head"><div><span class="kicker">${esc(d.category)}</span><h3>${esc(d.district)}${d.ward_block?" · "+esc(d.ward_block):""}</h3><p style="color:#9EAA9B">${esc(d.summary)}</p></div><span class="status-pill">${esc(d.status)}</span></div><p style="font-size:11px;color:#9EAA9B"><b>PNI:</b> ${d.pni_score} · <b>Priority:</b> ${esc(d.priority)} · <b>Community loop:</b> ${d.reopened_count||0} reopenings</p>${d.resolution_note?`<div class="result"><b>Resolution note:</b> ${esc(d.resolution_note)}</div>`:""}${d.resolution_evidence_url?`<p><a href="${esc(d.resolution_evidence_url)}" target="_blank">View resolution evidence →</a></p>`:""}${verify}<div class="timeline">${updates||"<p>No updates yet.</p>"}</div></div>`;
  }catch(error){if(!silent)box.innerHTML=`<p style="color:#C98F8F">${esc(error.message)}</p>`}
}
window.verifyResolution=async fixed=>{const id=$("tracking-id").value.trim().toUpperCase();const feedback=prompt(fixed?"Optional feedback about the repair:":"Tell the civic team what is still wrong:")||"";try{const r=await fetch(API+"/api/track/"+encodeURIComponent(id)+"/verify",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({fixed,feedback})});if(!r.ok)throw Error((await r.json()).detail||"Verification failed");toast(fixed?"Thanks — resolution verified.":"Thanks — complaint reopened.");lastTrackedStatus=null;track()}catch(e){toast(e.message)}};
$("track-btn").onclick=()=>{lastTrackedStatus=null;track();if("Notification" in window&&Notification.permission==="default")Notification.requestPermission().catch(()=>{})};
$("tracking-id").onkeydown=e=>{if(e.key==="Enter")$("track-btn").click()};
setInterval(()=>{if($("tracking-id").value.trim())track(true)},15000);

// ---------- public need map ----------
async function refreshMap(){try{const r=await fetch(API+"/api/dashboard/hotspots",{cache:"no-store"});if(!r.ok)throw Error();const hs=await r.json();markers.forEach(x=>map.removeLayer(x));markers=[];const bounds=[];hs.forEach(h=>{const lat=Number(h.lat),lon=Number(h.lon);if(!Number.isFinite(lat)||!Number.isFinite(lon))return;const color=scoreColor(Number(h.pni_score)||0),m=L.circleMarker([lat,lon],{radius:7+Math.sqrt(Number(h.complaint_count)||1)*2.5,color,fillColor:color,fillOpacity:.45,weight:2}).addTo(map);const statuses=Object.entries(h.status_counts||{}).map(([s,n])=>`${esc(s)}: ${n}`).join(" · ");m.bindPopup(`<div style="min-width:230px"><b>${esc(h.district)}</b>${h.ward_block?`<br><small>${esc(h.ward_block)}</small>`:""}<hr><b>${h.complaint_count}</b> reports · PNI ${h.pni_score}<br>Community signal: <b>${esc(h.community_signal)}</b><br>Top issue: ${esc(h.top_category)}<br>Statuses: ${statuses||"—"}${h.recurring?`<p style="color:#C9A96E"><b>↻ Recurring problem</b> · ${h.reopened_count} reopenings / ${h.resolution_cycles} resolution cycles</p>`:""}</div>`);markers.push(m);bounds.push([lat,lon])});if(bounds.length===1)map.setView(bounds[0],14);else if(bounds.length>1)map.fitBounds(bounds,{padding:[30,30],maxZoom:13});map.invalidateSize()}catch(e){console.warn("Map refresh failed",e)}}

// ---------- init ----------
map=L.map("map",{scrollWheelZoom:true}).setView([22.9734,78.6569],5);L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",{maxZoom:19,attribution:"&copy; OpenStreetMap contributors"}).addTo(map);setTimeout(()=>map.invalidateSize(),100);refreshMap();setInterval(refreshMap,20000);
if($("location-map"))initLocation();
