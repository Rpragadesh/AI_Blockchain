/* ModelSentinel dashboard behaviour.
 *
 * Progressive enhancement only: every page remains usable without JavaScript.
 * No external network calls are made from this file.
 */
(function () {
  "use strict";

  var body = document.body;

  // ---------------------------------------------------------------------
  // Responsive sidebar
  // ---------------------------------------------------------------------
  function openSidebar() {
    body.classList.add("sidebar-open");
    var firstLink = document.querySelector("#sidebar .nav-item");
    if (firstLink) {
      firstLink.focus({ preventScroll: true });
    }
  }

  function closeSidebar() {
    body.classList.remove("sidebar-open");
  }

  document.querySelectorAll("[data-sidebar-open]").forEach(function (trigger) {
    trigger.addEventListener("click", openSidebar);
  });

  document.querySelectorAll("[data-sidebar-close]").forEach(function (trigger) {
    trigger.addEventListener("click", closeSidebar);
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      closeSidebar();
    }
  });

  // Close the drawer after following a navigation link.
  document.querySelectorAll("#sidebar a.nav-item").forEach(function (link) {
    link.addEventListener("click", function () {
      closeSidebar();
    });
  });

  // ---------------------------------------------------------------------
  // Copy-to-clipboard buttons
  // ---------------------------------------------------------------------
  function fallbackCopy(text) {
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    var copied = false;
    try {
      copied = document.execCommand("copy");
    } catch (error) {
      copied = false;
    }
    document.body.removeChild(area);
    return copied;
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).then(
        function () {
          return true;
        },
        function () {
          return fallbackCopy(text);
        }
      );
    }
    return Promise.resolve(fallbackCopy(text));
  }

  function flashButton(button, label, cssClass) {
    if (!button.dataset.originalLabel) {
      button.dataset.originalLabel = button.textContent;
    }
    button.textContent = label;
    button.classList.remove("btn-outline-success", "btn-outline-danger");
    button.classList.add(cssClass);
    window.setTimeout(function () {
      button.textContent = button.dataset.originalLabel;
      button.classList.remove(cssClass);
    }, 1600);
  }

  document.addEventListener("click", function (event) {
    var trigger = event.target.closest("[data-copy]");
    if (!trigger) {
      return;
    }
    event.preventDefault();
    var value = trigger.getAttribute("data-copy") || "";
    if (!value) {
      flashButton(trigger, "Nothing to copy", "btn-outline-danger");
      return;
    }
    copyText(value).then(function (ok) {
      flashButton(
        trigger,
        ok ? "Copied" : "Copy failed",
        ok ? "btn-outline-success" : "btn-outline-danger"
      );
    });
  });

  // ---------------------------------------------------------------------
  // Destructive-action confirmation and submit loading state
  // ---------------------------------------------------------------------
  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (!(form instanceof HTMLFormElement)) {
      return;
    }

    var message = form.getAttribute("data-confirm");
    if (message && !window.confirm(message)) {
      event.preventDefault();
      return;
    }

    if (!form.hasAttribute("data-loading")) {
      return;
    }

    var buttons = form.querySelectorAll(
      'button[type="submit"], button:not([type])'
    );
    buttons.forEach(function (button) {
      if (button.dataset.loadingApplied === "1") {
        return;
      }
      button.dataset.loadingApplied = "1";
      button.dataset.originalHtml = button.innerHTML;
      button.disabled = true;
      button.innerHTML =
        '<span class="spinner-border spinner-border-sm me-1" aria-hidden="true"></span>' +
        "Working…";
    });
  });

  // Restore forms when the page is restored from the back/forward cache.
  window.addEventListener("pageshow", function () {
    document
      .querySelectorAll('button[data-loading-applied="1"]')
      .forEach(function (button) {
        button.disabled = false;
        if (button.dataset.originalHtml) {
          button.innerHTML = button.dataset.originalHtml;
        }
        button.removeAttribute("data-loading-applied");
      });
  });

  // ---------------------------------------------------------------------
  // Audit history search and assessment filter
  // ---------------------------------------------------------------------
  var auditSearch = document.getElementById("auditSearch");
  var auditFilter = document.getElementById("auditFilter");
  var auditTable = document.getElementById("auditTable");
  var auditEmpty = document.getElementById("auditEmpty");

  if (auditSearch && auditFilter && auditTable) {
    var auditRows = Array.prototype.slice.call(
      auditTable.querySelectorAll("tbody tr")
    );

    var applyAuditFilter = function () {
      var needle = auditSearch.value.trim().toLowerCase();
      var assessment = auditFilter.value;
      var visible = 0;

      auditRows.forEach(function (row) {
        var haystack = (row.getAttribute("data-search") || "").toLowerCase();
        var matchesText = !needle || haystack.indexOf(needle) !== -1;
        var matchesAssessment =
          !assessment || row.getAttribute("data-assessment") === assessment;
        var show = matchesText && matchesAssessment;
        row.classList.toggle("d-none", !show);
        if (show) {
          visible += 1;
        }
      });

      if (auditEmpty) {
        auditEmpty.classList.toggle("d-none", visible !== 0);
      }
      auditTable.classList.toggle("d-none", visible === 0);
      var counter = document.getElementById("auditVisibleCount");
      if (counter) {
        counter.textContent = visible + " of " + auditRows.length;
      }
    };

    auditSearch.addEventListener("input", applyAuditFilter);
    auditFilter.addEventListener("change", applyAuditFilter);
    applyAuditFilter();
  }

  // ---------------------------------------------------------------------
  // Small quality-of-life: warn before losing a pasted descriptor
  // ---------------------------------------------------------------------
  var descriptorText = document.getElementById("descriptor_json");
  if (descriptorText) {
    descriptorText.addEventListener("input", function () {
      descriptorText.dataset.dirty = "1";
    });
    window.addEventListener("beforeunload", function (event) {
      if (descriptorText.dataset.dirty === "1" && descriptorText.value.trim()) {
        event.preventDefault();
        event.returnValue = "";
      }
    });
  }

  // ---------------------------------------------------------------------
  // Lightweight 3D visuals (canvas, no external libs)
  // ---------------------------------------------------------------------
  // 3D hero visual (advanced fingerprint/data model, mouse-reactive)
  function initHero3D() {
    var canvas = document.getElementById('hero3d');
    if (!canvas) return;
    var ctx = canvas.getContext('2d');
    var w = 0, h = 0, t = 0, raf = 0, dpr = Math.min(window.devicePixelRatio || 1, 2), lastTs = 0;
    var mouse = {x:0,y:0,tx:0,ty:0};
    var dataLabels = [
      {text:'SHA-256', x:0.78, y:0.22, c:'#93c5fd'},
      {text:'ID: 0xA3F9', x:0.08, y:0.18, c:'#6ee7b7'},
      {text:'99.27%', x:0.80, y:0.78, c:'#fcd34d'},
      {text:'45 samples', x:0.08, y:0.80, c:'#c4b5fd'},
      {text:'match: true', x:0.72, y:0.52, c:'#34d399'},
      {text:'vector: 128d', x:0.06, y:0.52, c:'#67e8f9'}
    ];
    var nodes = [];
    for (var i=0;i<28;i++) nodes.push({a:Math.random()*Math.PI*2, r:90+Math.random()*75, y:(Math.random()-0.5)*140, s:1+Math.random()*2.2, sp:0.003+Math.random()*0.006});

    function resize() {
      var r = canvas.getBoundingClientRect();
      w = Math.max(320, Math.floor(r.width));
      h = Math.max(240, Math.floor(r.height));
      canvas.width = Math.floor(w * dpr);
      canvas.height = Math.floor(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    function P(x,y,z,rx,ry){
      var cy=Math.cos(ry),sy=Math.sin(ry),cx=Math.cos(rx),sx=Math.sin(rx);
      var dx=cy*x+sy*z, dz=-sy*x+cy*z; var dy=cx*y-sx*dz, dz2=sx*y+cx*dz;
      var f=520/(520+dz2); return [w*0.5+dx*f, h*0.5+dy*f, f, dz2];
    }
    function line(a,b,col,lw,alpha){ ctx.beginPath(); ctx.moveTo(a[0],a[1]); ctx.lineTo(b[0],b[1]); ctx.strokeStyle=col; ctx.globalAlpha=alpha==null?1:alpha; ctx.lineWidth=lw||1; ctx.stroke(); ctx.globalAlpha=1; }
    function dot(p,r,col,alpha){ ctx.beginPath(); ctx.arc(p[0],p[1],r,0,Math.PI*2); ctx.fillStyle=col; ctx.globalAlpha=alpha==null?1:alpha; ctx.fill(); ctx.globalAlpha=1; }

    function draw(ts) {
      if (!lastTs) lastTs = ts || 0;
      var dt = Math.min(0.05, ((ts || lastTs) - lastTs) / 1000);
      lastTs = ts || lastTs;
      t += dt * 0.8;
      var ease = 1 - Math.pow(0.86, dt * 60);
      mouse.x += (mouse.tx-mouse.x)*ease;
      mouse.y += (mouse.ty-mouse.y)*ease;
      var ry = t*0.55 + mouse.x*0.8;
      var rx = 0.35 + mouse.y*0.35;
      ctx.clearRect(0,0,w,h);

      var bg = ctx.createRadialGradient(w*0.5,h*0.48,10,w*0.5,h*0.5,w*0.62);
      bg.addColorStop(0,'rgba(56,189,248,0.12)'); bg.addColorStop(0.45,'rgba(99,102,241,0.10)'); bg.addColorStop(1,'rgba(0,0,0,0)');
      ctx.fillStyle=bg; ctx.fillRect(0,0,w,h);

      for(var gi=-4;gi<=4;gi++){
        var a1=P(-170, 92, gi*38, rx, ry), b1=P(170, 92, gi*38, rx, ry);
        var a2=P(gi*38, 92, -170, rx, ry), b2=P(gi*38, 92, 170, rx, ry);
        line(a1,b1,'rgba(99,102,241,0.10)',1); line(a2,b2,'rgba(99,102,241,0.10)',1);
      }

      // central 3D fingerprint core (layered node rings)
      for(var layer=0; layer<5; layer++){
        var lr = 46 + layer*18;
        var ly = -48 + layer*24;
        var count = 10 + layer*2;
        for(var i=0;i<count;i++){
          var ang = (i/count)*Math.PI*2 + t*(layer%2?0.6:-0.45) + layer*0.2;
          var px = Math.cos(ang)*lr;
          var pz = Math.sin(ang)*lr;
          var py = ly + Math.sin(ang*2+t+layer)*6;
          var p = P(px,py,pz,rx,ry);
          var alpha = 0.35 + (p[2]-0.7)*0.6;
          var col = layer%3===0 ? '#60a5fa' : (layer%3===1 ? '#34d399' : '#a78bfa');
          dot(p, 1.8 + (layer===2?0.8:0), col, Math.max(0.15, Math.min(0.95, alpha)));
          if(i%2===0){
            var p2 = P(Math.cos(ang+0.25)*lr, ly + Math.sin((ang+0.25)*2+t+layer)*6, Math.sin(ang+0.25)*lr, rx, ry);
            line(p,p2,'rgba(148,163,184,0.10)',1,0.8);
          }
        }
      }

      // outer rings
      [120, 150].forEach(function(rad, idx){
        ctx.beginPath();
        for(var a=0;a<=Math.PI*2+0.05;a+=0.05){
          var wob = Math.sin(a*6+t*2+idx)*3;
          var p=P(Math.cos(a+t*(idx? -0.25:0.25))*(rad+wob), Math.sin(a*2+t)*8 + (idx?18:-18), Math.sin(a+t*(idx? -0.25:0.25))*(rad+wob), rx, ry);
          if(a===0) ctx.moveTo(p[0],p[1]); else ctx.lineTo(p[0],p[1]);
        }
        ctx.strokeStyle = idx? 'rgba(52,211,153,0.28)' : 'rgba(96,165,250,0.35)';
        ctx.lineWidth = 1.2; ctx.stroke();
      });

      // fingerprint links
      for(var k=0;k<12;k++){
        var a1 = t*0.5 + k*(Math.PI*2/12);
        var a2 = a1 + 1.25 + Math.sin(t+k)*0.2;
        var pA = P(Math.cos(a1)*105, Math.sin(a1*1.5)*35, Math.sin(a1)*105, rx, ry);
        var pB = P(Math.cos(a2)*72, Math.sin(a2*1.3)*28, Math.sin(a2)*72, rx, ry);
        line(pA,pB,'rgba(125,211,252,0.14)',1);
        dot(pA,2.2,'#7dd3fc',0.8);
      }

      // scanning plane
      var scanY = Math.sin(t*1.2)*55;
      var scanL=P(-150,scanY,0,rx,ry), scanR=P(150,scanY,0,rx,ry);
      line(scanL,scanR,'rgba(34,211,238,0.35)',1.2);
      ctx.beginPath();
      for(var s=-150;s<=150;s+=10){ var sp=P(s,scanY, Math.sin((s/150)*Math.PI)*22, rx, ry); if(s===-150) ctx.moveTo(sp[0],sp[1]); else ctx.lineTo(sp[0],sp[1]); }
      ctx.strokeStyle='rgba(34,211,238,0.18)'; ctx.lineWidth=1; ctx.stroke();

      // floating data labels
      ctx.font = '11px "DM Sans", monospace';
      dataLabels.forEach(function(d, idx){
        var bob = Math.sin(t*1.1 + idx)*5;
        var dx = (d.x*w) + mouse.x*10*(idx%2?1:-1);
        var dy = (d.y*h) + bob + mouse.y*8;
        var txt = d.text;
        var tw = ctx.measureText(txt).width;
        ctx.globalAlpha = 0.16; ctx.fillStyle = d.c;
        ctx.fillRect(dx-5, dy-12, tw+10, 17);
        ctx.globalAlpha = 0.85; ctx.fillStyle = d.c;
        ctx.fillText(txt, dx, dy);
        ctx.globalAlpha = 1;
      });

      // core pulse
      var core = P(0,0,0,rx,ry);
      var pulse = 10 + (Math.sin(t*2)+1)*6;
      var grd = ctx.createRadialGradient(core[0],core[1],0,core[0],core[1],pulse+18);
      grd.addColorStop(0,'rgba(96,165,250,0.95)'); grd.addColorStop(0.5,'rgba(59,130,246,0.25)'); grd.addColorStop(1,'rgba(59,130,246,0)');
      ctx.fillStyle=grd; ctx.beginPath(); ctx.arc(core[0],core[1],pulse+18,0,Math.PI*2); ctx.fill();
      dot(core,4,'#eff6ff',1);

      // orbiting particles
      nodes.forEach(function(n){
        n.a += n.sp;
        var p = P(Math.cos(n.a)*n.r, n.y*0.6 + Math.sin(t+n.a)*8, Math.sin(n.a)*n.r, rx, ry);
        dot(p, n.s, 'rgba(203,213,225,0.75)', 0.75);
      });

      raf = window.requestAnimationFrame(draw);
    }

    function onMove(e){
      var rect = canvas.getBoundingClientRect();
      mouse.tx = ((e.clientX - rect.left) / rect.width - 0.5) * 2;
      mouse.ty = ((e.clientY - rect.top) / rect.height - 0.5) * 2;
    }
    function onLeave(){ if(!drag){ mouse.tx = 0; mouse.ty = 0; } }
    var drag=false, lastX=0, lastY=0;
    canvas.style.cursor='grab';
    canvas.style.touchAction='none';
    canvas.addEventListener('pointerdown', function(e){ drag=true; lastX=e.clientX; lastY=e.clientY; canvas.style.cursor='grabbing'; if(canvas.setPointerCapture) canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener('pointermove', function(e){ if(drag){ var dx=e.clientX-lastX, dy=e.clientY-lastY; mouse.tx += dx*0.01; mouse.ty += dy*0.008; mouse.tx=Math.max(-1.5,Math.min(1.5,mouse.tx)); mouse.ty=Math.max(-1.2,Math.min(1.2,mouse.ty)); lastX=e.clientX; lastY=e.clientY; } else { onMove(e); } });
    canvas.addEventListener('pointerup', function(){ drag=false; canvas.style.cursor='grab'; });
    canvas.addEventListener('pointercancel', function(){ drag=false; canvas.style.cursor='grab'; });
    canvas.addEventListener('pointerleave', function(){ if(!drag){ mouse.tx=0; mouse.ty=0; } });

    resize();
    draw();
    window.addEventListener('resize', resize);
    document.addEventListener('visibilitychange', function(){
      if (document.hidden) { if (raf) cancelAnimationFrame(raf); raf = 0; }
      else if (!raf) { lastTs = 0; raf = window.requestAnimationFrame(draw); }
    });
  }

  function initAbout3D() {
    var canvas = document.getElementById('about3d');
    if (!canvas) return;
    var ctx = canvas.getContext('2d');
    if (!ctx) return;
    var w=0,h=0,dpr=Math.min(window.devicePixelRatio||1,2),t=0,raf=0;
    function resize(){
      var r=canvas.getBoundingClientRect();
      w=Math.max(260, Math.floor(r.width)); h=Math.max(220, Math.floor(r.height));
      canvas.width=Math.floor(w*dpr); canvas.height=Math.floor(h*dpr); ctx.setTransform(dpr,0,0,dpr,0,0);
    }
    function P(x,y,z,rx,ry){
      var cy=Math.cos(ry), sy=Math.sin(ry), cx=Math.cos(rx), sx=Math.sin(rx);
      var dx=cy*x+sy*z, dz=-sy*x+cy*z; var dy=cx*y-sx*dz, dz2=sx*y+cx*dz;
      var f=280/(280+dz2*90); return [w/2+dx*f, h/2+dy*f, f];
    }
    function draw(){
      t+=0.01; ctx.clearRect(0,0,w,h);
      // sphere points
      for(var lat=-6;lat<=6;lat++){
        ctx.beginPath();
        for(var lon=0;lon<=36;lon++){
          var a=lon/36*Math.PI*2; var b=lat/7*Math.PI*0.45;
          var r=78; var x=Math.cos(b)*Math.cos(a)*r/70, y=Math.sin(b)*r/70, z=Math.cos(b)*Math.sin(a)*r/70;
          var p=P(x,y,z,0.35,t);
          if(lon===0) ctx.moveTo(p[0],p[1]); else ctx.lineTo(p[0],p[1]);
        }
        ctx.strokeStyle='rgba(99,102,241,0.28)'; ctx.lineWidth=1; ctx.stroke();
      }
      for(var lon2=0;lon2<12;lon2++){
        ctx.beginPath();
        for(var lat2=-18;lat2<=18;lat2++){
          var a2=lon2/12*Math.PI*2; var b2=lat2/18*Math.PI*0.5;
          var x2=Math.cos(b2)*Math.cos(a2)*1.1, y2=Math.sin(b2)*1.1, z2=Math.cos(b2)*Math.sin(a2)*1.1;
          var p2=P(x2,y2,z2,0.35,t);
          if(lat2===-18) ctx.moveTo(p2[0],p2[1]); else ctx.lineTo(p2[0],p2[1]);
        }
        ctx.strokeStyle='rgba(34,211,238,0.18)'; ctx.lineWidth=1; ctx.stroke();
      }
      // orbiting nodes
      [0,1,2].forEach(function(i){
        var a=t*0.9 + i*Math.PI*2/3; var x=Math.cos(a)*1.7, z=Math.sin(a)*1.7, y=Math.sin(t+i)*0.25;
        var p=P(x,y,z,0.35,t*0.6);
        ctx.beginPath(); ctx.arc(p[0],p[1],4,0,Math.PI*2); ctx.fillStyle=['#818cf8','#34d399','#fbbf24'][i]; ctx.fill();
        ctx.beginPath(); ctx.moveTo(w/2,h/2); ctx.lineTo(p[0],p[1]); ctx.strokeStyle='rgba(148,163,184,0.18)'; ctx.stroke();
      });
      ctx.beginPath(); ctx.arc(w/2,h/2,5,0,Math.PI*2); ctx.fillStyle='#e0e7ff'; ctx.fill();
      raf=window.requestAnimationFrame(draw);
    }
    resize(); draw();
    window.addEventListener('resize', function(){ resize(); });
    document.addEventListener('visibilitychange', function(){
      if(document.hidden){ if(raf) cancelAnimationFrame(raf); raf=0; }
      else if(!raf){ raf=requestAnimationFrame(draw); }
    });
  }

  // Scroll reveal (one by one)
  function initReveal3D(){
    var items = Array.prototype.slice.call(document.querySelectorAll('.reveal-3d'));
    if (!items.length) return;
    document.documentElement.classList.add('reveal-ready');
    if (!('IntersectionObserver' in window)) { items.forEach(function(el){ el.classList.add('is-visible'); }); return; }
    var io = new IntersectionObserver(function(entries){
      entries.forEach(function(entry){
        if(entry.isIntersecting){ entry.target.classList.add('is-visible'); io.unobserve(entry.target); }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -20px 0px' });
    items.forEach(function(el){ io.observe(el); });
    // safety: reveal anything already in view on load (staggered)
    window.requestAnimationFrame(function(){
      var visible = [];
      items.forEach(function(el){
        var r = el.getBoundingClientRect();
        if (r.top < window.innerHeight + 40 && r.bottom > -40 && r.left < window.innerWidth + 40 && r.right > -40) visible.push(el);
      });
      visible.forEach(function(el, i){ setTimeout(function(){ el.classList.add('is-visible'); }, i * 120); });
    });
  }

  // Extra 3D models (upgraded, first model is interactive)
  function makeCanvas3D(id, drawFn, opts){
    opts = opts || {};
    var canvas = document.getElementById(id); if(!canvas) return;
    var ctx = canvas.getContext('2d'); if(!ctx) return;
    var w=0,h=0,dpr=Math.min(window.devicePixelRatio||1,2),t=0,raf=0,lastTs=0;
    var rotX = opts.rotX || 0.35, rotY = 0, targetRotX = rotX, targetRotY = 0, drag=false, lastX=0,lastY=0, velX=0, velY=0, userInteracted=false;
    function resize(){ var r=canvas.getBoundingClientRect(); w=Math.max(260,Math.floor(r.width)); h=Math.max(220,Math.floor(r.height)); canvas.width=Math.floor(w*dpr); canvas.height=Math.floor(h*dpr); ctx.setTransform(dpr,0,0,dpr,0,0); }
    function P(x,y,z,rx,ry){
      if (Array.isArray(x)){ ry=z; rx=y; z=x[2]; y=x[1]; x=x[0]; }
      var cy=Math.cos(ry),sy=Math.sin(ry),cx=Math.cos(rx),sx=Math.sin(rx);
      var dx=cy*x+sy*z, dz=-sy*x+cy*z; var dy=cx*y-sx*dz, dz2=sx*y+cx*dz;
      var f=420/(420+dz2*140); return [w/2+dx*f*110, h/2+dy*f*110, f, dz2];
    }
    function line(a,b,color,width){ ctx.beginPath(); ctx.moveTo(a[0],a[1]); ctx.lineTo(b[0],b[1]); ctx.strokeStyle=color; ctx.lineWidth=width||1; ctx.stroke(); }
    function dot(p,r,color,alpha){ ctx.beginPath(); ctx.arc(p[0],p[1],r,0,Math.PI*2); ctx.fillStyle=color; ctx.globalAlpha=alpha==null?1:alpha; ctx.fill(); ctx.globalAlpha=1; }
    function loop(ts){
      if (!lastTs) lastTs = ts || 0;
      var dt = Math.min(0.05, ((ts || lastTs) - lastTs) / 1000);
      lastTs = ts || lastTs;
      t += dt * 1.0;
      if (!drag) {
        if (opts.interactive) {
          targetRotY += velX * dt * 60;
          targetRotX += velY * dt * 60;
          velX *= Math.pow(0.92, dt * 60);
          velY *= Math.pow(0.92, dt * 60);
          targetRotX = Math.max(-1.1, Math.min(1.1, targetRotX));
          if (Math.abs(velX) < 0.0003 && Math.abs(velY) < 0.0003 && !userInteracted) { targetRotY += dt * 0.45; }
          else if (Math.abs(velX) < 0.0003 && Math.abs(velY) < 0.0003) { targetRotY += dt * 0.18; }
        } else {
          targetRotY += dt * 0.45;
        }
      }
      var ease = 1 - Math.pow(0.88, dt * 60);
      rotY += (targetRotY - rotY) * (opts.interactive ? ease : 1);
      rotX += (targetRotX - rotX) * (opts.interactive ? ease : 1);
      ctx.clearRect(0,0,w,h);
      // background glow
      var g = ctx.createRadialGradient(w*0.5,h*0.45,10,w*0.5,h*0.5,w*0.55);
      g.addColorStop(0,'rgba(47,180,255,0.16)'); g.addColorStop(0.5,'rgba(99,102,241,0.08)'); g.addColorStop(1,'rgba(0,0,0,0)');
      ctx.fillStyle=g; ctx.fillRect(0,0,w,h);
      drawFn(ctx,w,h,t,P,rotX,rotY,line,dot);
      raf=requestAnimationFrame(loop);
    }
    if (opts.interactive) {
      canvas.style.cursor = 'grab';
      canvas.style.touchAction = 'none';
      var onDown = function(e){ drag=true; userInteracted=true; velX=0; velY=0; lastX=e.clientX; lastY=e.clientY; canvas.style.cursor='grabbing'; if(canvas.setPointerCapture) canvas.setPointerCapture(e.pointerId); };
      var onMove = function(e){ if(!drag) return; var dx=e.clientX-lastX, dy=e.clientY-lastY; targetRotY += dx*0.007; targetRotX += dy*0.005; targetRotX=Math.max(-1.2,Math.min(1.2,targetRotX)); velX = dx*0.003; velY = dy*0.0025; lastX=e.clientX; lastY=e.clientY; };
      var onUp = function(e){ drag=false; canvas.style.cursor='grab'; };
      canvas.addEventListener('pointerdown', onDown);
      canvas.addEventListener('pointermove', onMove);
      canvas.addEventListener('pointerup', onUp);
      canvas.addEventListener('pointerleave', onUp);
      canvas.addEventListener('pointercancel', onUp);
    }
    resize(); loop();
    window.addEventListener('resize', resize);
    document.addEventListener('visibilitychange', function(){ if(document.hidden){ if(raf) cancelAnimationFrame(raf); raf=0; } else if(!raf){ lastTs=0; raf=requestAnimationFrame(loop);} });
  }

  function initExtra3D(){
    // 1) Live metrics model (interactive: drag/touch to rotate)
    makeCanvas3D('model3dMetrics', function(ctx,w,h,t,P,rotX,rotY,line,dot){
      var pts=[[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]].map(function(p){ return [p[0]*1.05,p[1]*0.72,p[2]*1.05]; });
      var edges=[[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
      // floor grid
      for(var gi=-3;gi<=3;gi++){
        var a1=P([-2.2,1.2,gi*0.55], rotX, rotY); var b1=P([2.2,1.2,gi*0.55], rotX, rotY);
        var a2=P([gi*0.55,1.2,-2.2], rotX, rotY); var b2=P([gi*0.55,1.2,2.2], rotX, rotY);
        line(a1,b1,'rgba(96,165,250,0.10)',1); line(a2,b2,'rgba(96,165,250,0.10)',1);
      }
      // outer ring
      for(var rI=0;rI<2;rI++){
        var rad=1.75 + rI*0.35; var tilt = 0.2 + rI*0.15;
        ctx.beginPath();
        for(var a=0;a<=Math.PI*2+0.08;a+=0.08){
          var x=Math.cos(a+t*(rI? -0.4:0.4))*rad;
          var z=Math.sin(a+t*(rI? -0.4:0.4))*rad;
          var y=Math.sin(a*2+t)*0.08 + (rI?0.15:-0.15);
          var pr=P([x,y,z], rotX+tilt, rotY);
          if(a===0) ctx.moveTo(pr[0],pr[1]); else ctx.lineTo(pr[0],pr[1]);
        }
        ctx.strokeStyle = rI? 'rgba(52,211,153,0.45)' : 'rgba(47,180,255,0.55)';
        ctx.lineWidth = 1.4; ctx.stroke();
      }
      // cube edges
      edges.forEach(function(e){
        var a=P(pts[e[0]],rotX,rotY), b=P(pts[e[1]],rotX,rotY);
        line(a,b,'rgba(129,170,255,0.95)',1.6);
      });
      // inner core
      var core=P([0,0,0],rotX,rotY);
      var grd=ctx.createRadialGradient(core[0],core[1],0,core[0],core[1],26);
      grd.addColorStop(0,'rgba(96,165,250,0.95)'); grd.addColorStop(1,'rgba(96,165,250,0.0)');
      ctx.fillStyle=grd; ctx.beginPath(); ctx.arc(core[0],core[1],26,0,Math.PI*2); ctx.fill();
      dot(core,4.5,'#e0f2fe',1);
      // nodes + links to core
      pts.forEach(function(p,i){
        var pr=P(p,rotX,rotY);
        line(core,pr,'rgba(99,102,241,0.25)',1);
        dot(pr,3.2, i%2? '#93c5fd':'#6ee7b7', 1);
        // pulse
        var pulse = (Math.sin(t*2+i)+1)/2;
        ctx.beginPath(); ctx.arc(pr[0],pr[1],6+pulse*4,0,Math.PI*2); ctx.strokeStyle='rgba(147,197,253,'+(0.12+pulse*0.12)+')'; ctx.lineWidth=1; ctx.stroke();
      });
      // orbiting data points
      for(var k=0;k<18;k++){
        var ang=t*0.8 + k*(Math.PI*2/18);
        var rr=1.95 + Math.sin(t+k)*0.08;
        var pr2=P([Math.cos(ang)*rr, Math.sin(t*1.2+k)*0.35, Math.sin(ang)*rr], rotX, rotY);
        dot(pr2, 1.8, k%3===0?'#34d399':(k%3===1?'#60a5fa':'#fbbf24'), 0.9);
      }
      // label hint
      ctx.fillStyle='rgba(184,199,218,0.7)'; ctx.font='11px "DM Sans", Arial'; ctx.fillText('Drag to rotate', 14, h-14);
    }, {interactive:true, rotX:0.45});

    // 2) Analysis 3D model (helix + network)
    makeCanvas3D('model3dCharts', function(ctx,w,h,t,P,rotX,rotY,line,dot){
      // base plane
      for(var gi=-3;gi<=3;gi++){
        var a1=P([-2.1,-1.0,gi*0.6], rotX, rotY); var b1=P([2.1,-1.0,gi*0.6], rotX, rotY);
        var a2=P([gi*0.6,-1.0,-2.1], rotX, rotY); var b2=P([gi*0.6,-1.0,2.1], rotX, rotY);
        line(a1,b1,'rgba(148,163,184,0.10)',1); line(a2,b2,'rgba(148,163,184,0.10)',1);
      }
      // double helix
      for(var s=0;s<90;s++){
        var p1=s/89; var ang=p1*Math.PI*4 + t; var y=1.1 - p1*2.2;
        var r=1.1;
        var a=P([Math.cos(ang)*r, y, Math.sin(ang)*r], rotX, rotY);
        var b=P([Math.cos(ang+Math.PI)*r, y, Math.sin(ang+Math.PI)*r], rotX, rotY);
        dot(a,1.8,'rgba(96,165,250,0.9)',0.9);
        dot(b,1.8,'rgba(167,139,250,0.9)',0.9);
        if(s%6===0){ line(a,b,'rgba(148,163,184,0.25)',1); }
        if(s>0){
          var p0=(s-1)/89; var ang0=p0*Math.PI*4+t; var y0=1.1-p0*2.2;
          line(P([Math.cos(ang0)*r,y0,Math.sin(ang0)*r],rotX,rotY),a,'rgba(96,165,250,0.45)',1.2);
          line(P([Math.cos(ang0+Math.PI)*r,y0,Math.sin(ang0+Math.PI)*r],rotX,rotY),b,'rgba(167,139,250,0.45)',1.2);
        }
      }
      // scanning ring
      ctx.beginPath();
      for(var a3=0;a3<=Math.PI*2+0.06;a3+=0.06){ var pr=P([Math.cos(a3)*1.7, Math.sin(t*1.5)*0.2, Math.sin(a3)*1.7], rotX, rotY); if(a3===0) ctx.moveTo(pr[0],pr[1]); else ctx.lineTo(pr[0],pr[1]); }
      ctx.strokeStyle='rgba(52,211,153,0.55)'; ctx.lineWidth=1.6; ctx.stroke();
      // floating nodes
      [[1.8,0.6,0.2,'#34d399'],[-1.7,0.1,-0.4,'#60a5fa'],[0.4,-0.8,1.7,'#fbbf24'],[-0.6,0.8,-1.6,'#f472b6']].forEach(function(n,i){
        var pr=P([n[0],n[1]+Math.sin(t+i)*0.08,n[2]],rotX,rotY);
        dot(pr,4,n[3],0.95);
        ctx.beginPath(); ctx.arc(pr[0],pr[1],10,0,Math.PI*2); ctx.strokeStyle=n[3]; ctx.globalAlpha=0.18; ctx.lineWidth=1.2; ctx.stroke(); ctx.globalAlpha=1;
      });
    }, {rotX:0.35});

    // 3) Trust-chain 3D model (blockchain blocks)
    makeCanvas3D('model3dWorkflow', function(ctx,w,h,t,P,rotX,rotY,line,dot){
      // floor grid
      for(var gi=-4;gi<=4;gi++){
        var a1=P([-3.0,-1.1,gi*0.5], rotX, rotY); var b1=P([3.0,-1.1,gi*0.5], rotX, rotY);
        line(a1,b1,'rgba(96,165,250,0.08)',1);
      }
      function drawCube(cx,cy,cz,sx,sy,sz,color,alpha){
        var v=[[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]].map(function(p){ return [cx+p[0]*sx, cy+p[1]*sy, cz+p[2]*sz]; });
        var ed=[[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
        // faces (simple)
        var faces=[[0,1,2,3],[4,5,6,7],[0,1,5,4],[2,3,7,6],[1,2,6,5],[0,3,7,4]];
        faces.forEach(function(f,fi){
          ctx.beginPath();
          f.forEach(function(idx,j){ var pr=P(v[idx],rotX,rotY); if(j===0) ctx.moveTo(pr[0],pr[1]); else ctx.lineTo(pr[0],pr[1]); });
          ctx.closePath(); ctx.fillStyle=color; ctx.globalAlpha = alpha * (fi<2?0.16:0.10); ctx.fill(); ctx.globalAlpha=1;
        });
        ed.forEach(function(e){ line(P(v[e[0]],rotX,rotY), P(v[e[1]],rotX,rotY), color, 1.4); });
      }
      var blocks = [
        {x:-2.1, c:'rgba(96,165,250,1)', label:'B'},
        {x:-0.7, c:'rgba(52,211,153,1)', label:'C'},
        {x:0.7,  c:'rgba(251,191,36,1)', label:'A'},
        {x:2.1,  c:'rgba(167,139,250,1)', label:'V'}
      ];
      // connection beam
      var left=P([-2.4,0,0],rotX,rotY), right=P([2.4,0,0],rotX,rotY);
      line(left,right,'rgba(148,163,184,0.35)',2);
      blocks.forEach(function(b,i){
        var bob = Math.sin(t*1.4 + i)*0.08;
        drawCube(b.x,bob,0,0.42,0.32,0.42,b.c,1);
        // link nodes
        var p1=P([b.x-0.42,bob,0],rotX,rotY), p2=P([b.x+0.42,bob,0],rotX,rotY);
        dot(p1,2.5,'#e2e8f0',0.9); dot(p2,2.5,'#e2e8f0',0.9);
        // vertical signal
        var top=P([b.x,bob-0.35,0],rotX,rotY);
        var up=P([b.x,bob-0.9 - (Math.sin(t*2+i)+1)*0.12,0],rotX,rotY);
        line(top,up,b.c,1);
        dot(up,2.2,b.c,0.9);
      });
      // moving packet
      var px = -2.4 + ((t*0.35 % 4.8));
      var pack=P([px, Math.sin(t*2)*0.05, 0], rotX, rotY);
      dot(pack,4,'#ffffff',0.95);
      ctx.beginPath(); ctx.arc(pack[0],pack[1],10,0,Math.PI*2); ctx.strokeStyle='rgba(255,255,255,0.18)'; ctx.lineWidth=1; ctx.stroke();
      // orbit particles
      for(var i=0;i<22;i++){ var ang=t*0.6+i*0.29; var pr=P([Math.cos(ang)*2.8, Math.sin(ang*1.3)*0.65, Math.sin(ang)*1.1],rotX,rotY); dot(pr,1.5,'rgba(148,163,184,0.7)',0.7); }
    }, {rotX:0.38});
  }

  // hook into existing init
  var _oldInit = function(){ initHero3D(); initAbout3D(); };
  // replace previous DOMContentLoaded hook by running once more safely
  function initFeature3D(){
    var canvas = document.getElementById('featureHero3d');
    if (!canvas) return;
    var kind = canvas.getAttribute('data-feature') || 'behavioral-fingerprinting';
    var map = {
      'behavioral-fingerprinting': function(ctx,w,h,t,P,rx,ry,line,dot){
        // fingerprint rings + data nodes
        for(var r=0;r<5;r++){
          ctx.beginPath();
          for(var a=0;a<=Math.PI*2+0.05;a+=0.05){
            var rr=0.55+r*0.28 + Math.sin(a*4+t+r)*0.04;
            var pr=P([Math.cos(a+t*0.2)*rr, (r-2)*0.18, Math.sin(a+t*0.2)*rr], rx, ry);
            if(a===0) ctx.moveTo(pr[0],pr[1]); else ctx.lineTo(pr[0],pr[1]);
          }
          ctx.strokeStyle=['rgba(96,165,250,0.8)','rgba(52,211,153,0.7)','rgba(167,139,250,0.7)','rgba(96,165,250,0.5)','rgba(52,211,153,0.4)'][r]; ctx.lineWidth=1.4; ctx.stroke();
        }
        for(var i=0;i<24;i++){ var a=t*0.5+i*(Math.PI*2/24); var rr=1.5; var p=P([Math.cos(a)*rr, Math.sin(a*2+t)*0.25, Math.sin(a)*rr],rx,ry); dot(p,2.2,i%2?'#60a5fa':'#34d399',0.9); }
        var c=P([0,0,0],rx,ry); dot(c,5,'#eff6ff',1);
      },
      'blockchain-anchor': function(ctx,w,h,t,P,rx,ry,line,dot){
        var blocks=[{x:-1.8,c:'#60a5fa'},{x:-0.6,c:'#34d399'},{x:0.6,c:'#fbbf24'},{x:1.8,c:'#a78bfa'}];
        function cube(cx,cy,cz,s,col){ var v=[[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]].map(function(p){return [cx+p[0]*s,cy+p[1]*s*0.7,cz+p[2]*s];}); var ed=[[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]]; ed.forEach(function(e){ line(P(v[e[0]],rx,ry),P(v[e[1]],rx,ry),col,1.4); }); }
        line(P([-2.2,0,0],rx,ry),P([2.2,0,0],rx,ry),'rgba(148,163,184,0.35)',2);
        blocks.forEach(function(b,i){ var bob=Math.sin(t*1.3+i)*0.1; cube(b.x,bob,0,0.38,b.c); dot(P([b.x,bob-0.55,0],rx,ry),2.2,b.c,0.9); });
        var px=-2.2+((t*0.45)%4.4); dot(P([px,0,0],rx,ry),4,'#fff',0.95);
      },
      'drift-anomaly-rules': function(ctx,w,h,t,P,rx,ry,line,dot){
        for(var i=-3;i<=3;i++){ line(P([-2, -1.2, i*0.4],rx,ry),P([2,-1.2,i*0.4],rx,ry),'rgba(148,163,184,0.1)',1); line(P([i*0.4,-1.2,-2],rx,ry),P([i*0.4,-1.2,2],rx,ry),'rgba(148,163,184,0.1)',1); }
        for(var s=0;s<60;s++){ var p=s/59; var ang=p*Math.PI*3+t; var y=1-p*2; var r=0.9+p*0.7; var pr=P([Math.cos(ang)*r,y,Math.sin(ang)*r],rx,ry); dot(pr,2, s>40?'#fbbf24':'#60a5fa',0.9); if(s>0){ var p0=(s-1)/59; var ang0=p0*Math.PI*3+t; var y0=1-p0*2; var r0=0.9+p0*0.7; line(P([Math.cos(ang0)*r0,y0,Math.sin(ang0)*r0],rx,ry),pr, s>40?'rgba(251,191,36,0.5)':'rgba(96,165,250,0.5)',1.2);} }
        dot(P([1.2,-0.7,0.8],rx,ry),5,'#f87171',0.9);
      },
      'audit-reports': function(ctx,w,h,t,P,rx,ry,line,dot){
        // stacked report sheets
        for(var i=0;i<4;i++){
          var zOff = -0.9 + i*0.6; var yOff = -0.6 + i*0.35; var rot = (i-1.5)*0.08;
          var corners=[[-1.1,yOff,-0.7+zOff],[1.1,yOff,-0.7+zOff],[1.1,yOff,0.7+zOff],[-1.1,yOff,0.7+zOff]].map(function(p){ var x=p[0]*Math.cos(rot)-p[2]*Math.sin(rot); var z=p[0]*Math.sin(rot)+p[2]*Math.cos(rot); return [x,p[1],z];});
          ctx.beginPath(); corners.forEach(function(p,idx){ var pr=P(p,rx,ry); if(idx===0) ctx.moveTo(pr[0],pr[1]); else ctx.lineTo(pr[0],pr[1]); }); ctx.closePath();
          ctx.fillStyle=['rgba(96,165,250,0.12)','rgba(52,211,153,0.12)','rgba(251,191,36,0.12)','rgba(167,139,250,0.12)'][i]; ctx.fill();
          ctx.strokeStyle=['#60a5fa','#34d399','#fbbf24','#a78bfa'][i]; ctx.lineWidth=1.3; ctx.stroke();
          for(var l=0;l<3;l++){ var y2=yOff; var z1=-0.35+zOff+l*0.2; line(P([-0.75,y2,z1],rx,ry),P([0.75,y2,z1],rx,ry),'rgba(203,213,225,0.35)',1); }
        }
      },
      'safe-candidate-upload': function(ctx,w,h,t,P,rx,ry,line,dot){
        // shield + file cube
        var shield=[]; for(var a=0;a<=Math.PI*2+0.08;a+=0.08){ shield.push([Math.cos(a)*1.2, Math.sin(a)*1.5, 0]); }
        ctx.beginPath(); shield.forEach(function(p,i){ var pr=P(p,rx,ry); if(i===0) ctx.moveTo(pr[0],pr[1]); else ctx.lineTo(pr[0],pr[1]); }); ctx.closePath(); ctx.strokeStyle='rgba(52,211,153,0.8)'; ctx.lineWidth=1.8; ctx.stroke(); ctx.fillStyle='rgba(52,211,153,0.06)'; ctx.fill();
        // inner cube (safe file)
        var v=[[-0.45,-0.35,-0.35],[0.45,-0.35,-0.35],[0.45,0.35,-0.35],[-0.45,0.35,-0.35],[-0.45,-0.35,0.35],[0.45,-0.35,0.35],[0.45,0.35,0.35],[-0.45,0.35,0.35]];
        var ed=[[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
        ed.forEach(function(e){ line(P(v[e[0]],rx,ry),P(v[e[1]],rx,ry),'#60a5fa',1.4); });
        dot(P([0,0,0],rx,ry),3,'#93c5fd',1);
        for(var i=0;i<18;i++){ var a=t*0.6+i*0.35; dot(P([Math.cos(a)*1.8,Math.sin(a*1.4)*0.9,Math.sin(a)*1.1],rx,ry),1.6,'rgba(148,163,184,0.7)',0.7); }
      }
    };
    var draw = map[kind] || map['behavioral-fingerprinting'];
    makeCanvas3D('featureHero3d', function(ctx,w,h,t,P,rx,ry,line,dot){ draw(ctx,w,h,t,P,rx,ry,line,dot); }, {interactive:true, rotX:0.35});
  }

  function initVisuals(){ initHero3D(); initAbout3D(); initExtra3D(); initFeature3D(); initReveal3D(); }
  if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', initVisuals); }
  else { initVisuals(); }
})();


// Guidance chatbot (local rule-based)
(function(){
  var fab = document.getElementById('chatFab');
  var panel = document.getElementById('chatPanel');
  var closeBtn = document.getElementById('chatClose');
  var body = document.getElementById('chatBody');
  var form = document.getElementById('chatForm');
  var input = document.getElementById('chatInput');
  if (!fab || !panel || !body || !form || !input) return;

  function openChat(){ panel.classList.add('open'); panel.setAttribute('aria-hidden','false'); fab.setAttribute('aria-expanded','true'); setTimeout(function(){ input.focus(); }, 50); }
  function closeChat(){ panel.classList.remove('open'); panel.setAttribute('aria-hidden','true'); fab.setAttribute('aria-expanded','false'); }
  fab.addEventListener('click', function(){ panel.classList.contains('open') ? closeChat() : openChat(); });
  if (closeBtn) closeBtn.addEventListener('click', closeChat);

  function addMsg(text, who){
    var div = document.createElement('div');
    div.className = 'chat-msg ' + (who === 'user' ? 'user' : 'bot');
    div.textContent = text;
    body.appendChild(div);
    body.scrollTop = body.scrollHeight;
  }

  function answer(q){
    var s = (q || '').toLowerCase();
    if (!s.trim()) return "Please type a question.";
    if (s.includes('run') || s.includes('start') || s.includes('setup') || s.includes('install')) {
      return "To run the project:\n1) Terminal 1: cd blockchain && npx hardhat node\n2) Terminal 2: cd P:\\AI_Blockchain, activate .venv, then python run.py\n3) Open http://127.0.0.1:5000\nIf chain was restarted, redeploy/register the contract (see docs/RUN.md).";
    }
    if (s.includes('baseline')) {
      return "Baseline page shows the trusted reference model and its fingerprint (SHA-256). It is generated from the fixed reference dataset. Use it as the trusted anchor before analyzing candidates.";
    }
    if (s.includes('candidate') || s.includes('analy') || s.includes('compare')) {
      return "Go to Candidates page: select a demo candidate (or upload a JSON descriptor) and click Analyze. The system compares behavior against the baseline, computes agreement/drift/anomaly flags, and stores an audit record.";
    }
    if (s.includes('upload') || s.includes('json')) {
      return "Upload accepts a JSON model descriptor only (safe by design). It does NOT accept .pkl/.joblib executable model files. Use the sample JSON format shown on the Candidates page.";
    }
    if (s.includes('blockchain') || s.includes('chain') || s.includes('contract') || s.includes('verify')) {
      return "Blockchain verification compares the candidate fingerprint hash with the trusted baseline hash registered on the local Hardhat smart contract. If the node/contract is unavailable, local analysis still works but on-chain verification is marked unavailable.";
    }
    if (s.includes('report') || s.includes('export') || s.includes('pdf') || s.includes('csv')) {
      return "Open an audit/comparison result, then use Export to download JSON, CSV, or PDF. Reports include hashes, metrics, anomaly flags, and blockchain status for audit evidence.";
    }
    if (s.includes('anomaly') || s.includes('attack') || s.includes('tamper')) {
      return "Important: this tool reports behavioral anomaly / fingerprint mismatch / verification failure. It does NOT prove an attack. A legitimate retrain can also cause differences; review the metrics and context.";
    }
    if (s.includes('metric') || s.includes('agreement') || s.includes('drift')) {
      return "Key metrics: prediction agreement, confidence/probability drift, and anomaly rule flags. Higher disagreement/drift means the candidate behaves differently from the trusted baseline on the fixed reference set.";
    }
    if (s.includes('3d') || s.includes('model')) {
      return "The 3D models visualize the workflow: hero fingerprint model (drag to rotate), metrics cube, analysis model, and trust-chain model. Scroll down the dashboard to see them appear one by one.";
    }
    if (s.includes('dark') || s.includes('theme')) {
      return "The UI uses a dark premium theme. If you see old light styling, hard refresh the browser with Ctrl+F5.";
    }
    if (s.includes('help') || s.includes('how') || s.includes('what')) {
      return "I can help with: running the project, baseline, candidate analysis, JSON upload rules, blockchain verification, reports/exports, and how to interpret anomaly results. What do you want to do?";
    }
    return "I can guide you on setup, baseline, candidate analysis, blockchain verification, reports, and interpreting results. Try asking: 'How do I analyze a candidate?' or 'What does verification failed mean?'";
  }

  function handleSend(text){
    var q = (text || '').trim();
    if (!q) return;
    addMsg(q, 'user');
    var reply = answer(q);
    setTimeout(function(){ addMsg(reply, 'bot'); }, 180);
  }

  form.addEventListener('submit', function(e){ e.preventDefault(); var q = input.value; input.value=''; handleSend(q); });
  body.addEventListener('click', function(e){
    var chip = e.target.closest('.chat-chip');
    if (chip) { handleSend(chip.getAttribute('data-q') || chip.textContent); }
  });
})();
