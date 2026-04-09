// Face recognition (existing feature preserved)
const video = document.getElementById("video");
if (video) {
  navigator.mediaDevices.getUserMedia({ video: true })
    .then(stream => { video.srcObject = stream; })
    .catch(() => {});
}
function registerFace() {
  const el = document.getElementById("status"); if(el) el.innerText="Registering...";
  fetch("/register_face",{method:"POST"}).then(r=>r.json()).then(d=>{if(el)el.innerText="Status: "+d.status});
}
function loginFace() {
  const el = document.getElementById("status"); if(el) el.innerText="Scanning...";
  fetch("/login_face").then(r=>r.json()).then(d=>{if(el)el.innerText="Status: "+d.status});
}