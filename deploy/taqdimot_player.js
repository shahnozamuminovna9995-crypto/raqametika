/* RaqamEtika – taqdimot pleyeri: slaydlarni chizish, animatsiyalar, o‘tishlar, 24 pedagogik o‘yin dvigateli,
   namoyish rejimi (lazer, chizish, taymer, izohlar) va video darslik avtoijrosi.
   Ushbu fayl eksport qilingan HTML taqdimot ichiga ham to‘liq joylanadi – tashqi kutubxonasiz ishlaydi. */
"use strict";
(function (root) {
  const E = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const SIZE = { "16:9": [1280, 720], "4:3": [960, 720], "1:1": [760, 760] };
  const shuffle = a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };

  /* ------------------------------------------------------------------ CSS */
  const CSS = `
.tq-slide{position:relative;overflow:hidden;background:var(--bg);color:var(--tx);font-family:var(--font);box-sizing:border-box;padding:64px 80px 56px;display:flex;flex-direction:column;font-size:calc(26px*var(--fs));line-height:1.38}
.tq-slide *{box-sizing:border-box}
.tq-slide h2{font-size:calc(46px*var(--fs));margin:0 0 22px;color:var(--pr);line-height:1.15;font-weight:800;letter-spacing:-.01em;position:relative;z-index:2}
.tq-slide .tq-body{flex:1;position:relative;z-index:2;min-height:0}
.tq-slide ul.tq-ul{margin:0;padding:0;list-style:none;display:flex;flex-direction:column;gap:14px}
.tq-slide ul.tq-ul li{position:relative;padding:12px 18px 12px 54px;background:var(--sf);border-radius:14px;box-shadow:0 2px 10px rgba(0,0,0,.06)}
.tq-slide ul.tq-ul li:before{content:attr(data-n);position:absolute;left:12px;top:50%;transform:translateY(-50%);width:30px;height:30px;border-radius:50%;background:var(--pr);color:var(--onpr);font-size:16px;font-weight:700;display:flex;align-items:center;justify-content:center}
.tq-dense ul.tq-ul{gap:8px}.tq-dense ul.tq-ul li{padding:8px 14px 8px 50px;font-size:.84em}
.tq-slide .tq-foot{position:absolute;left:80px;right:80px;bottom:16px;display:flex;justify-content:space-between;font-size:15px;color:var(--mu);z-index:3}
.tq-slide .tq-prog{position:absolute;left:0;bottom:0;height:5px;background:var(--ac);z-index:3}
.tq-deco{position:absolute;inset:0;z-index:1;pointer-events:none}
.hs1:not(.tq-center) h2{padding-bottom:12px;border-bottom:4px solid var(--ac);display:inline-block;align-self:flex-start}.hs2:not(.tq-center) h2{background:var(--pr);color:var(--onpr);padding:10px 22px;border-radius:14px;align-self:flex-start;font-size:calc(40px*var(--fs))}.hs2:not(.tq-center) h2 .tq-hic{background:var(--onpr);color:var(--pr)}
.tq-hero{position:relative;z-index:2;display:grid;grid-template-columns:1.15fr .85fr;gap:40px;align-items:center;width:100%;height:100%;text-align:left}
.tq-hero .tq-chip{margin-bottom:26px}.tq-hero h2{font-size:calc(66px*var(--fs));line-height:1.05;margin:0 0 22px;text-align:left}
.tq-hero .tq-sub{text-align:left;font-size:calc(24px*var(--fs));opacity:.85}.tq-hero .tq-line{width:120px;height:6px;border-radius:6px;background:var(--ac);margin:0 0 22px}
.tq-art{position:relative;width:100%;aspect-ratio:1/1;max-height:560px;justify-self:center}
.tq-art .ring{position:absolute;inset:4%;border-radius:50%;border:3px dashed var(--pr);opacity:.25;animation:tqSpin 60s linear infinite}
.tq-art .orb{position:absolute;inset:14%;border-radius:50%;background:radial-gradient(circle at 32% 28%,#fff8 0,transparent 32%),linear-gradient(140deg,var(--pr),var(--ac));box-shadow:0 30px 70px -20px var(--pr);display:flex;align-items:center;justify-content:center;overflow:hidden}
.tq-art .orb b{font-size:170px;line-height:1;filter:drop-shadow(0 10px 18px rgba(0,0,0,.25));color:#fff}
.tq-art .orb img{width:100%;height:100%;object-fit:cover}
.tq-art .bub{position:absolute;width:92px;height:92px;border-radius:26px;background:var(--sf);box-shadow:0 14px 30px -10px rgba(0,0,0,.25);display:flex;align-items:center;justify-content:center;font-size:46px;animation:tqFloat 6s ease-in-out infinite}
.tq-art .bub:nth-child(3){left:-2%;top:12%}.tq-art .bub:nth-child(4){right:-2%;top:6%;animation-delay:-1.5s}.tq-art .bub:nth-child(5){left:2%;bottom:6%;animation-delay:-3s}.tq-art .bub:nth-child(6){right:0;bottom:12%;animation-delay:-4.5s}
@keyframes tqFloat{0%,100%{transform:translateY(0)}50%{transform:translateY(-14px)}}@keyframes tqSpin{to{transform:rotate(360deg)}}
.tq-noanim .tq-art .bub,.tq-noanim .tq-art .ring{animation:none}
.tq-slide h2 .tq-hic{display:inline-flex;align-items:center;justify-content:center;width:1.25em;height:1.25em;border-radius:.32em;background:var(--ac);color:var(--onac);font-size:.72em;margin-right:.4em;vertical-align:.12em}

.tq-center{justify-content:center;align-items:center;text-align:center}
.tq-center h2{font-size:calc(64px*var(--fs));margin-bottom:18px}
.tq-sub{font-size:calc(30px*var(--fs));color:var(--mu);position:relative;z-index:2}
.tq-chip{display:inline-block;padding:6px 16px;border-radius:999px;background:var(--ac);color:var(--onac);font-weight:700;font-size:18px;margin-bottom:22px;position:relative;z-index:2}
.tq-grid2{display:grid;grid-template-columns:1fr 1fr;gap:26px;height:100%}
.tq-card{background:var(--sf);border-radius:18px;padding:20px 24px;box-shadow:0 4px 18px rgba(0,0,0,.07)}
.tq-card h3{margin:0 0 10px;color:var(--pr);font-size:1.05em}
.tq-card ul{margin:0;padding-left:1.1em}
.tq-quote{font-size:calc(40px*var(--fs));font-style:italic;line-height:1.35;border-left:10px solid var(--ac);padding:10px 0 10px 34px;margin:30px 0}
.tq-qa{color:var(--mu);font-size:.95em;text-align:right}
.tq-tl{display:flex;gap:0;align-items:stretch;height:100%;position:relative;padding-top:30px}
.tq-tl:before{content:"";position:absolute;left:0;right:0;top:52px;height:6px;background:linear-gradient(90deg,var(--pr),var(--ac));border-radius:3px}
.tq-tl>div{flex:1;padding:0 10px;position:relative}
.tq-tl b{display:inline-flex;align-items:center;justify-content:center;min-width:48px;height:48px;padding:0 10px;border-radius:24px;background:var(--pr);color:var(--onpr);position:relative;z-index:2;font-size:.8em}
.tq-tl p{margin:16px 0 0;font-size:.78em;background:var(--sf);padding:12px;border-radius:12px}
.tq-steps{display:flex;gap:16px;align-items:stretch;flex-wrap:wrap}
.tq-steps>div{flex:1 1 180px;background:var(--sf);border-radius:16px;padding:18px;position:relative;border-top:8px solid var(--pr);font-size:.82em}
.tq-steps>div:nth-child(even){border-top-color:var(--ac)}
.tq-steps i{display:block;font-style:normal;font-weight:800;color:var(--pr);font-size:1.5em;margin-bottom:6px}
.tq-cycle{position:relative;width:560px;height:430px;margin:0 auto}
.tq-cycle>div{position:absolute;width:190px;padding:12px;border-radius:16px;background:var(--sf);border:3px solid var(--pr);text-align:center;font-size:.72em;transform:translate(-50%,-50%)}
.tq-cycle svg{position:absolute;inset:0}
.tq-tbl{width:100%;border-collapse:separate;border-spacing:0;font-size:.8em;background:var(--sf);border-radius:14px;overflow:hidden}
.tq-tbl th{background:var(--pr);color:var(--onpr);text-align:left;padding:12px 16px}
.tq-tbl td{padding:11px 16px;border-top:1px solid rgba(127,127,127,.18)}
.tq-chart{display:flex;align-items:flex-end;gap:26px;height:420px;padding:10px 20px 0;border-bottom:3px solid var(--mu)}
.tq-chart>div{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%}
.tq-chart .bar{width:100%;border-radius:12px 12px 0 0;background:linear-gradient(180deg,var(--ac),var(--pr));transform-origin:bottom}
.tq-chart .v{font-weight:800;margin-bottom:6px}.tq-chart .l{font-size:.7em;margin-top:8px;text-align:center;color:var(--mu);position:absolute;bottom:-40px}
.tq-chart>div{position:relative}
.tq-formula{font-family:"Cambria Math",Cambria,"Times New Roman",serif;font-size:calc(52px*var(--fs));text-align:center;padding:34px;background:var(--sf);border-radius:20px;margin:10px 0 24px;border:3px dashed var(--ac)}
.tq-code{font-family:Consolas,"Courier New",monospace;font-size:calc(20px*var(--fs));background:#0d1117;color:#e6edf3;border-radius:16px;padding:22px 26px;white-space:pre;overflow:hidden;line-height:1.5;box-shadow:inset 0 0 0 1px rgba(255,255,255,.08)}
.tq-code .k{color:#ff7b72}.tq-code .s{color:#a5d6ff}.tq-code .c{color:#8b949e}.tq-code .n{color:#79c0ff}
.tq-terms{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.tq-terms>div{background:var(--sf);border-radius:14px;padding:14px 18px;border-left:8px solid var(--ac);font-size:.78em}
.tq-terms b{color:var(--pr);display:block;font-size:1.12em;margin-bottom:4px}
.tq-problem{font-size:calc(40px*var(--fs));font-weight:700;text-align:center;padding:40px;border-radius:24px;background:var(--sf);border:4px solid var(--ac);margin:auto 0}
.tq-problem:before{content:"?";display:block;font-size:2.2em;color:var(--ac);line-height:1}
.tq-img{display:grid;grid-template-columns:1.2fr 1fr;gap:28px;height:100%}
.tq-img .ph{background:var(--sf);border-radius:18px;display:flex;align-items:center;justify-content:center;font-size:110px;overflow:hidden;border:3px dashed rgba(127,127,127,.35)}
.tq-img .ph img{width:100%;height:100%;object-fit:cover}
.tq-warn li{border-left:8px solid #ef4444}
.tq-thanks h2{font-size:calc(72px*var(--fs))}
/* animatsiyalar */
.tq-a{opacity:0}
.tq-a.on{opacity:1;animation-duration:var(--tqd);animation-fill-mode:both;animation-timing-function:cubic-bezier(.2,.75,.25,1)}
.tq-noanim .tq-a{opacity:1}
.an-fade.on{animation-name:tqFade}.an-up.on{animation-name:tqUp}.an-left.on{animation-name:tqLeft}.an-right.on{animation-name:tqRight}
.an-zoom.on{animation-name:tqZoom}.an-pop.on{animation-name:tqPop}.an-flip.on{animation-name:tqFlip}.an-rotate.on{animation-name:tqRot}
.an-blur.on{animation-name:tqBlur}.an-drop.on{animation-name:tqDrop}.an-type.on{animation-name:tqType;animation-timing-function:steps(28,end)}
.an-bounce.on{animation-name:tqBounce}.an-swing.on{animation-name:tqSwing}.an-none.on{animation:none}
@keyframes tqFade{from{opacity:0}to{opacity:1}}
@keyframes tqUp{from{opacity:0;transform:translateY(46px)}to{opacity:1;transform:none}}
@keyframes tqLeft{from{opacity:0;transform:translateX(-80px)}to{opacity:1;transform:none}}
@keyframes tqRight{from{opacity:0;transform:translateX(80px)}to{opacity:1;transform:none}}
@keyframes tqZoom{from{opacity:0;transform:scale(.6)}to{opacity:1;transform:none}}
@keyframes tqPop{0%{opacity:0;transform:scale(.3)}70%{opacity:1;transform:scale(1.08)}100%{transform:none}}
@keyframes tqFlip{from{opacity:0;transform:perspective(900px) rotateX(-85deg)}to{opacity:1;transform:none}}
@keyframes tqRot{from{opacity:0;transform:rotate(-12deg) scale(.85)}to{opacity:1;transform:none}}
@keyframes tqBlur{from{opacity:0;filter:blur(14px)}to{opacity:1;filter:none}}
@keyframes tqDrop{0%{opacity:0;transform:translateY(-120px)}60%{opacity:1;transform:translateY(10px)}100%{transform:none}}
@keyframes tqType{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}
@keyframes tqBounce{0%{opacity:0;transform:translateY(60px)}50%{opacity:1;transform:translateY(-14px)}75%{transform:translateY(6px)}100%{transform:none}}
@keyframes tqSwing{0%{opacity:0;transform:rotate(8deg)}40%{opacity:1;transform:rotate(-5deg)}70%{transform:rotate(2deg)}100%{transform:none}}
.tr-in.tr-fade{animation:tqFade .7s both}.tr-in.tr-slide{animation:tqTrSlide .7s cubic-bezier(.2,.8,.2,1) both}
.tr-in.tr-zoom{animation:tqTrZoom .7s both}.tr-in.tr-flip{animation:tqTrFlip .8s both}.tr-in.tr-cube{animation:tqTrCube .8s both;transform-origin:left center}
.tr-in.tr-cover{animation:tqTrCover .7s cubic-bezier(.2,.8,.2,1) both}
@keyframes tqTrSlide{from{transform:translateX(100%)}to{transform:none}}
@keyframes tqTrZoom{from{opacity:0;transform:scale(1.25)}to{opacity:1;transform:none}}
@keyframes tqTrFlip{from{transform:perspective(1600px) rotateY(90deg)}to{transform:none}}
@keyframes tqTrCube{from{transform:perspective(1600px) rotateY(-80deg);opacity:.4}to{transform:none;opacity:1}}
@keyframes tqTrCover{from{transform:translateY(100%)}to{transform:none}}
/* o‘yinlar */
.tg{height:100%;display:flex;flex-direction:column;gap:14px;font-size:.82em}
.tg-head{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.tg-tag{background:var(--ac);color:var(--onac);border-radius:999px;padding:4px 14px;font-weight:700;font-size:.72em}
.tg-desc{color:var(--mu);font-size:.8em}
.tg-btn{font:inherit;font-size:.8em;border:0;border-radius:12px;padding:10px 18px;background:var(--pr);color:var(--onpr);cursor:pointer;font-weight:700}
.tg-btn.ghost{background:transparent;color:var(--pr);box-shadow:inset 0 0 0 2px var(--pr)}
.tg-btn:disabled{opacity:.45;cursor:default}
.tg-q{font-size:1.1em;font-weight:700;background:var(--sf);border-radius:16px;padding:18px 22px}
.tg-opts{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.tg-opt{font:inherit;font-size:.92em;text-align:left;border:3px solid transparent;background:var(--sf);color:var(--tx);border-radius:14px;padding:14px 18px;cursor:pointer;box-shadow:0 2px 8px rgba(0,0,0,.06)}
.tg-opt b{display:inline-flex;width:34px;height:34px;border-radius:50%;background:var(--pr);color:var(--onpr);align-items:center;justify-content:center;margin-right:10px}
.tg-opt.ok{border-color:#16a34a;background:#dcfce7;color:#14532d}.tg-opt.bad{border-color:#dc2626;background:#fee2e2;color:#7f1d1d}
.tg-row{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.tg-sp{flex:1}
.tg-score{font-weight:800;color:var(--pr)}
.tg-timer{font-weight:800;font-variant-numeric:tabular-nums;background:var(--sf);border-radius:10px;padding:6px 12px}
.tg-timer.low{background:#fee2e2;color:#b91c1c}
.tg-cols{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.tg-it{background:var(--sf);border-radius:12px;padding:10px 14px;cursor:pointer;border:3px solid transparent;margin-bottom:8px;font-size:.86em;user-select:none}
.tg-it.sel{border-color:var(--ac)}.tg-it.ok{border-color:#16a34a;opacity:.55;cursor:default}.tg-it.bad{border-color:#dc2626}
.tg-mem{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;flex:1}
.tg-card{perspective:800px;cursor:pointer;min-height:90px}
.tg-card>div{position:relative;width:100%;height:100%;transition:transform .5s;transform-style:preserve-3d}
.tg-card.open>div{transform:rotateY(180deg)}
.tg-card .f,.tg-card .b{position:absolute;inset:0;backface-visibility:hidden;border-radius:14px;display:flex;align-items:center;justify-content:center;text-align:center;padding:8px;font-size:.66em}
.tg-card .f{background:linear-gradient(135deg,var(--pr),var(--ac));color:#fff;font-size:1.4em;font-weight:800}
.tg-card .b{background:var(--sf);transform:rotateY(180deg);border:3px solid var(--pr)}
.tg-card.done .b{border-color:#16a34a;background:#dcfce7;color:#14532d}
.tg-blank{display:inline-block;min-width:140px;border-bottom:4px solid var(--ac);text-align:center;font-weight:800;color:var(--ac)}
.tg-ord{display:flex;flex-direction:column;gap:8px}
.tg-ord>div{display:flex;align-items:center;gap:10px;background:var(--sf);border-radius:12px;padding:10px 12px;font-size:.84em;transition:transform .3s}
.tg-ord button{font:inherit;border:0;background:var(--pr);color:var(--onpr);border-radius:8px;width:36px;height:32px;cursor:pointer}
.tg-ord>div.ok{box-shadow:inset 0 0 0 3px #16a34a}.tg-ord>div.bad{box-shadow:inset 0 0 0 3px #dc2626}
.tg-wheel{display:flex;gap:26px;align-items:center;flex:1}
.tg-wheel .w{position:relative;width:400px;height:400px;flex:none}
.tg-wheel svg{width:100%;height:100%;transition:transform 4.2s cubic-bezier(.12,.8,.12,1)}
.tg-wheel .ptr{position:absolute;top:-6px;left:50%;transform:translateX(-50%);width:0;height:0;border:18px solid transparent;border-top:34px solid var(--tx);z-index:3}
.tg-boxes{display:grid;grid-template-columns:repeat(5,1fr);gap:14px}
.tg-box{aspect-ratio:1.4;border-radius:16px;background:linear-gradient(135deg,var(--pr),var(--ac));color:#fff;font-weight:900;font-size:2em;display:flex;align-items:center;justify-content:center;cursor:pointer;transition:transform .2s}
.tg-box:hover{transform:scale(1.05)}.tg-box.used{opacity:.3}
.tg-ladder{display:flex;gap:24px;flex:1;align-items:flex-end}
.tg-ladder .st{display:flex;flex-direction:column-reverse;gap:6px;width:200px}
.tg-ladder .st div{height:34px;border-radius:8px;background:var(--sf);display:flex;align-items:center;padding-left:12px;font-size:.7em}
.tg-ladder .st div.on{background:linear-gradient(90deg,var(--pr),var(--ac));color:#fff;font-weight:800}
.tg-letters{display:flex;gap:10px;flex-wrap:wrap;justify-content:center}
.tg-letters span{width:62px;height:70px;border-radius:12px;background:var(--sf);display:flex;align-items:center;justify-content:center;font-size:1.5em;font-weight:900;color:var(--pr);border-bottom:6px solid var(--ac)}
.tg-kb{display:flex;flex-wrap:wrap;gap:6px;justify-content:center}
.tg-kb button{font:inherit;font-size:.7em;width:44px;height:40px;border:0;border-radius:8px;background:var(--sf);color:var(--tx);cursor:pointer;font-weight:700}
.tg-kb button.hit{background:#16a34a;color:#fff}.tg-kb button.miss{background:#dc2626;color:#fff}
.tg-venn{position:relative;height:380px}
.tg-venn .c{position:absolute;top:0;width:430px;height:360px;border-radius:50%;opacity:.9;display:flex;flex-direction:column;padding:60px 40px;font-size:.66em;gap:6px}
.tg-venn .c.a{left:40px;background:color-mix(in srgb,var(--pr) 22%,transparent);border:4px solid var(--pr);align-items:flex-start;padding-right:170px}
.tg-venn .c.b{right:40px;background:color-mix(in srgb,var(--ac) 22%,transparent);border:4px solid var(--ac);align-items:flex-end;padding-left:170px;text-align:right}
.tg-venn .mid{position:absolute;left:50%;top:70px;transform:translateX(-50%);width:170px;text-align:center;font-size:.62em;display:flex;flex-direction:column;gap:6px}
.tg-venn h4{margin:0 0 6px;font-size:1.3em}
.tg-ed{min-height:40px;background:var(--sf);border-radius:10px;padding:8px 12px;outline:none;font-size:.8em;border:2px dashed rgba(127,127,127,.35)}
.tg-ed:focus{border-color:var(--ac)}
.tg-kwl{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;flex:1}
.tg-kwl>div{display:flex;flex-direction:column;gap:8px}
.tg-kwl h4{margin:0;background:var(--pr);color:var(--onpr);border-radius:10px;padding:10px;text-align:center}
.tg-kwl .tg-ed{flex:1}
.tg-ins td.m{cursor:pointer;text-align:center;font-size:1.3em;width:70px}
.tg-ins td.m.on{background:var(--ac);color:var(--onac);font-weight:900}
.tg-hats{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.tg-hat{border-radius:16px;padding:16px;cursor:pointer;border:4px solid transparent;background:var(--sf);display:flex;gap:12px;align-items:center;font-size:.8em}
.tg-hat i{width:56px;height:56px;border-radius:50%;flex:none;box-shadow:inset 0 -8px 0 rgba(0,0,0,.2);border:2px solid rgba(127,127,127,.4)}
.tg-hat.on{border-color:var(--ac);transform:scale(1.03)}
.tg-cl{position:relative;flex:1;min-height:380px}
.tg-cl svg{position:absolute;inset:0;width:100%;height:100%}
.tg-cl .n{position:absolute;transform:translate(-50%,-50%);background:var(--sf);border:3px solid var(--ac);border-radius:14px;padding:8px 14px;font-size:.66em;max-width:200px;text-align:center}
.tg-cl .n.c0{background:var(--pr);color:var(--onpr);border-color:var(--pr);font-weight:800;font-size:.86em}
.tg-in{font:inherit;font-size:.8em;padding:8px 12px;border-radius:10px;border:2px solid rgba(127,127,127,.4);background:var(--sf);color:var(--tx);flex:1}
.tg-fish svg{width:100%;height:360px}
.tg-msg{font-weight:800;font-size:1.05em}
.tg-msg.ok{color:#16a34a}.tg-msg.bad{color:#dc2626}
/* pleyer */
.tqp{position:fixed;inset:0;z-index:9999;background:#000;display:flex;align-items:center;justify-content:center;outline:none}
.tqp-stage{position:relative}
.tqp-stage>.tq-slide,.tqp-stage>.tqp-sc{position:absolute;left:0;top:0;transform-origin:0 0}.tqp-sc>.tq-slide{position:relative}
.tqp-bar{position:fixed;left:50%;bottom:14px;transform:translateX(-50%);display:flex;gap:6px;align-items:center;background:rgba(15,23,42,.82);color:#fff;border-radius:14px;padding:6px 8px;font:14px system-ui,sans-serif;opacity:.15;transition:opacity .3s;z-index:5;backdrop-filter:blur(6px)}
.tqp-bar:hover,.tqp.ui .tqp-bar{opacity:1}
.tqp-bar button{font:inherit;background:transparent;color:#fff;border:0;border-radius:8px;padding:6px 9px;cursor:pointer;min-width:34px}
.tqp-bar button:hover,.tqp-bar button.on{background:rgba(255,255,255,.18)}
.tqp-bar .cnt{padding:0 8px;font-variant-numeric:tabular-nums}
.tqp-notes{position:fixed;left:16px;right:16px;bottom:70px;max-height:30vh;overflow:auto;background:rgba(15,23,42,.92);color:#e2e8f0;border-radius:12px;padding:14px 18px;font:16px/1.5 system-ui,sans-serif;display:none;z-index:5}
.tqp.notes .tqp-notes{display:block}
.tqp-cap{position:fixed;left:50%;bottom:76px;transform:translateX(-50%);max-width:82vw;background:rgba(0,0,0,.72);color:#fff;font:600 22px/1.4 system-ui,sans-serif;padding:8px 18px;border-radius:10px;text-align:center;display:none;z-index:4}
.tqp.caps .tqp-cap:not(:empty){display:block}
.tqp-draw{position:fixed;inset:0;z-index:3;pointer-events:none}
.tqp.draw .tqp-draw{pointer-events:auto;cursor:crosshair}
.tqp-laser{position:fixed;width:18px;height:18px;border-radius:50%;background:#ef4444;box-shadow:0 0 18px 6px rgba(239,68,68,.75);pointer-events:none;z-index:6;display:none;transform:translate(-50%,-50%)}
.tqp.laser{cursor:none}.tqp.laser .tqp-laser{display:block}
.tqp-black{position:fixed;inset:0;background:#000;z-index:7;display:none}
.tqp.black .tqp-black{display:block}
.tqp-grid{position:fixed;inset:0;z-index:8;background:rgba(2,6,23,.95);overflow:auto;padding:30px;display:none;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px;align-content:start}
.tqp.grid .tqp-grid{display:grid}
.tqp-grid div{cursor:pointer;color:#cbd5e1;font:13px system-ui}
.tqp-grid .th{position:relative;overflow:hidden;border-radius:8px;border:3px solid transparent}
.tqp-grid .th.cur{border-color:#38bdf8}
.tqp-rec{position:fixed;top:14px;right:16px;background:#dc2626;color:#fff;font:700 14px system-ui;padding:6px 12px;border-radius:999px;z-index:9;display:none;animation:tqFade 1s infinite alternate}
.tqp.rec .tqp-rec{display:block}
.tqp.rec .tqp-bar{display:none}
.tq-thumb{position:relative;overflow:hidden;background:#fff}
.tq-thumb>.tq-slide{position:absolute;left:0;top:0;transform-origin:0 0;pointer-events:none}
`;
  function ensureCss(doc) {
    doc = doc || document;
    if (doc.getElementById("tq-css")) return;
    const st = doc.createElement("style"); st.id = "tq-css"; st.textContent = CSS; doc.head.appendChild(st);
  }

  /* ------------------------------------------------------------------ dizayn bezaklari */
  const lum = h => { h = h.replace("#", ""); const r = parseInt(h.substr(0, 2), 16), g = parseInt(h.substr(2, 2), 16), b = parseInt(h.substr(4, 2), 16); return (.299 * r + .587 * g + .114 * b); };
  const on = h => lum(h) > 150 ? "#111827" : "#ffffff";
  /* ---------------- generativ dizaynlar: 36 rang × 6 sxema × 4 uyg‘unlik × 10 bezak × 6 shrift × 3 sarlavha = 155 520 */
  const GEN = { hues: 36, schemes: ["yorug‘", "yumshoq", "tungi", "yorqin", "pastel", "kontrast"], harm: [180, 120, 40, 150], styles: ["klassik", "tolqin", "geometrik", "gradient", "minimal", "nuqta", "pufak", "ramka", "chiziq", "setka"],
    fonts: ["'Segoe UI', Roboto, Arial, sans-serif", "Georgia, 'Times New Roman', serif", "'Trebuchet MS', 'Segoe UI', sans-serif", "Verdana, 'Segoe UI', sans-serif", "'Palatino Linotype', Palatino, Georgia, serif", "Tahoma, 'Segoe UI', sans-serif"], heads: 3 };
  GEN.total = GEN.hues * GEN.schemes.length * GEN.harm.length * GEN.styles.length * GEN.fonts.length * GEN.heads;
  const hsl = (h, s, l) => { s /= 100; l /= 100; const k = n => (n + h / 30) % 12, a = s * Math.min(l, 1 - l), f = n => l - a * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1))); return "#" + [f(0), f(8), f(4)].map(x => Math.round(x * 255).toString(16).padStart(2, "0")).join(""); };
  function genDesign(id) {
    let n = Math.abs(parseInt(String(id).replace(/\D/g, ""), 10) || 0) % GEN.total;
    const take = m => { const r = n % m; n = Math.floor(n / m); return r; };
    const hi = take(GEN.hues), sc = take(GEN.schemes.length), hm = take(GEN.harm.length), st = take(GEN.styles.length), fo = take(GEN.fonts.length), hd = take(GEN.heads);
    const h = hi * 10, h2 = (h + GEN.harm[hm]) % 360;
    const dk = x => (x >= 40 && x <= 190 ? 9 : 0);  // sariq-yashil ranglar oq fonda ko‘rinishi uchun to‘qroq
    const S = [
      { bg: hsl(h, 40, 97), sf: "#ffffff", pr: hsl(h, 70, 38 - dk(h)), ac: hsl(h2, 75, 48 - dk(h2)), tx: hsl(h, 30, 12), mu: hsl(h, 12, 38), dark: false },
      { bg: hsl(h, 35, 93), sf: hsl(h, 40, 98), pr: hsl(h, 45, 40 - dk(h)), ac: hsl(h2, 50, 55 - dk(h2)), tx: hsl(h, 25, 16), mu: hsl(h, 12, 40), dark: false },
      { bg: hsl(h, 35, 10), sf: hsl(h, 30, 16), pr: hsl(h, 80, 66), ac: hsl(h2, 85, 62), tx: hsl(h, 20, 94), mu: hsl(h, 15, 72), dark: true },
      { bg: hsl(h, 70, 96), sf: "#ffffff", pr: hsl(h, 90, 42 - dk(h)), ac: hsl(h2, 95, 50 - dk(h2)), tx: hsl(h, 40, 12), mu: hsl(h, 15, 35), dark: false },
      { bg: hsl(h, 60, 95), sf: hsl(h, 70, 99), pr: hsl(h, 50, 48 - dk(h)), ac: hsl(h2, 60, 62 - dk(h2)), tx: hsl(h, 30, 20), mu: hsl(h, 15, 42), dark: false },
      { bg: "#ffffff", sf: hsl(h, 25, 96), pr: hsl(h, 85, 30), ac: hsl(h2, 90, 45), tx: "#0b0b0f", mu: "#4b5563", dark: false }][sc];
    return { id: "g" + String(id).replace(/\D/g, ""), name: `${GEN.schemes[sc]} · ${GEN.styles[st]} · ${h}°`, style: GEN.styles[st], bg: S.bg, surface: S.sf, primary: S.pr, accent: S.ac, text: S.tx, muted: S.mu, font: GEN.fonts[fo], dark: S.dark, head: hd };
  }
  const randDesignId = () => "g" + Math.floor(Math.random() * GEN.total);
  function vars(d, deck) {
    const fs = ((deck.opts && deck.opts.font) || 100) / 100;
    const sp = (deck.anim && deck.anim.speed) || 1;
    return `--bg:${d.bg};--sf:${d.surface};--pr:${d.primary};--ac:${d.accent};--tx:${d.text};--mu:${d.muted};--font:${d.font};--onpr:${on(d.primary)};--onac:${on(d.accent)};--fs:${fs};--tqd:${(0.7 / sp).toFixed(2)}s`;
  }
  function deco(d, big, W, H) {
    const p = d.primary, a = d.accent;
    switch (d.style) {
      case "klassik":
        return `<svg class="tq-deco" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none"><rect width="${W}" height="${big ? 22 : 14}" fill="${p}"/><rect y="${H - 8}" width="${W}" height="8" fill="${a}"/>${big ? "" : `<rect x="80" y="${H - 52}" width="${W - 160}" height="1.5" fill="${p}" opacity=".35"/>`}</svg>`;
      case "tolqin":
        return `<svg class="tq-deco" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none"><path d="M0 ${H * .82} C ${W * .25} ${H * .7}, ${W * .45} ${H * .95}, ${W * .7} ${H * .84} S ${W} ${H * .78}, ${W} ${H * .78} V ${H} H 0Z" fill="${p}" opacity=".18"/><path d="M0 ${H * .9} C ${W * .3} ${H * .8}, ${W * .6} ${H}, ${W} ${H * .86} V ${H} H 0Z" fill="${a}" opacity=".28"/>${big ? `<path d="M0 0 H ${W} V ${H * .12} C ${W * .7} ${H * .22}, ${W * .3} ${H * .02}, 0 ${H * .14}Z" fill="${p}" opacity=".14"/>` : ""}</svg>`;
      case "geometrik":
        return `<svg class="tq-deco" viewBox="0 0 ${W} ${H}"><circle cx="${W - 40}" cy="40" r="${big ? 190 : 120}" fill="${p}" opacity=".13"/><circle cx="${W - 120}" cy="${big ? 150 : 90}" r="${big ? 70 : 42}" fill="${a}" opacity=".35"/><polygon points="0,${H} ${big ? 260 : 160},${H} 0,${H - (big ? 260 : 160)}" fill="${a}" opacity=".22"/><rect x="${big ? 60 : 30}" y="${H - (big ? 120 : 80)}" width="${big ? 46 : 28}" height="${big ? 46 : 28}" fill="${p}" opacity=".35" transform="rotate(20 ${big ? 80 : 44} ${H - 100})"/></svg>`;
      case "gradient":
        return `<div class="tq-deco" style="background:radial-gradient(circle at 92% 8%, ${p}33, transparent 42%),radial-gradient(circle at 4% 96%, ${a}38, transparent 40%)${big ? `,linear-gradient(135deg, ${p}22, transparent 60%)` : ""}"></div>`;
      case "minimal":
        return `<svg class="tq-deco" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none"><rect x="0" y="0" width="${big ? 14 : 8}" height="${H}" fill="${p}"/>${big ? "" : `<rect x="80" y="${H - 50}" width="60" height="4" fill="${a}"/>`}</svg>`;
      case "nuqta":
        return `<svg class="tq-deco" viewBox="0 0 ${W} ${H}"><defs><pattern id="tqdp" width="28" height="28" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="2.4" fill="${p}" opacity=".22"/></pattern></defs><rect x="${W * .62}" y="0" width="${W * .38}" height="${H * (big ? .55 : .3)}" fill="url(#tqdp)"/><rect x="0" y="${H * .74}" width="${W * .22}" height="${H * .26}" fill="url(#tqdp)"/><circle cx="${W * .06}" cy="${H * .12}" r="${big ? 60 : 30}" fill="${a}" opacity=".3"/></svg>`;
      case "pufak":
        return `<svg class="tq-deco" viewBox="0 0 ${W} ${H}"><path d="M${W * .78} ${-H * .05} C ${W * 1.05} ${H * .02}, ${W * 1.02} ${H * .42}, ${W * .86} ${H * .38} S ${W * .66} ${H * .2}, ${W * .78} ${-H * .05}Z" fill="${p}" opacity=".16"/><path d="M${-W * .04} ${H * .78} C ${W * .08} ${H * .62}, ${W * .26} ${H * .8}, ${W * .2} ${H * 1.04} L ${-W * .04} ${H * 1.04}Z" fill="${a}" opacity=".26"/>${big ? `<circle cx="${W * .5}" cy="${H * .96}" r="70" fill="${p}" opacity=".08"/>` : ""}</svg>`;
      case "ramka":
        return `<svg class="tq-deco" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none"><rect x="18" y="18" width="${W - 36}" height="${H - 36}" fill="none" stroke="${p}" stroke-width="${big ? 4 : 2.5}" rx="22" opacity=".5"/><path d="M18 120 V40 Q18 18 40 18 H120" fill="none" stroke="${a}" stroke-width="10" stroke-linecap="round"/><path d="M${W - 18} ${H - 120} V${H - 40} Q${W - 18} ${H - 18} ${W - 40} ${H - 18} H${W - 120}" fill="none" stroke="${a}" stroke-width="10" stroke-linecap="round"/></svg>`;
      case "chiziq":
        return `<svg class="tq-deco" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">${[0, 1, 2, 3].map(k => `<rect x="${W - 260 + k * 46}" y="-40" width="${big ? 22 : 14}" height="${H + 80}" fill="${k % 2 ? a : p}" opacity="${.1 + k * .05}" transform="rotate(18 ${W - 200} ${H / 2})"/>`).join("")}<rect x="0" y="${H - 10}" width="${W * .4}" height="10" fill="${p}"/></svg>`;
      case "setka":
        return `<svg class="tq-deco" viewBox="0 0 ${W} ${H}"><defs><pattern id="tqgp" width="48" height="48" patternUnits="userSpaceOnUse"><path d="M48 0H0V48" fill="none" stroke="${p}" stroke-width="1" opacity=".12"/></pattern></defs><rect width="${W}" height="${H}" fill="url(#tqgp)"/><rect x="${W - 210}" y="34" width="150" height="150" rx="34" fill="${a}" opacity=".22" transform="rotate(12 ${W - 135} 109)"/></svg>`;
    }
    return "";
  }

  /* ------------------------------------------------------------------ slayd HTML */
  const hlCode = c => E(c).replace(/(#.*|\/\/.*)$/gm, '<span class="c">$1</span>')
    .replace(/(&quot;.*?&quot;|&#39;.*?&#39;)/g, '<span class="s">$1</span>')
    .replace(/\b(def|return|if|else|elif|for|while|in|import|from|class|print|function|const|let|var|int|float|public|static|void|true|false|True|False|None|null|new)\b/g, '<span class="k">$1</span>')
    .replace(/\b(\d+(?:\.\d+)?)\b/g, '<span class="n">$1</span>');

  function bodyHtml(s, d, A) {
    const ex = s.extra || {}, it = s.items || [];
    const a = (i, extra) => `class="tq-a ${A}${extra ? " " + extra : ""}" data-st="${i}"`;
    const ul = (items, cls) => `<ul class="tq-ul ${cls || ""}">${items.map((x, i) => `<li ${a(i + 1)} data-n="${i + 1}">${E(x)}</li>`).join("")}</ul>`;
    switch (s.type) {
      case "title": case "section": case "thanks":
        return null;
      case "quote":
        return `<div ${a(1)}><div class="tq-quote">«${E(ex.text || it[0] || "")}»</div><div class="tq-qa">— ${E(ex.author || "")}</div></div>`;
      case "timeline": {
        const rows = it.map(x => { const m = String(x).split(/\s+[—–-]\s+/); return [m[0], m.slice(1).join(" – ") || ""]; });
        return `<div class="tq-tl">${rows.map((r, i) => `<div ${a(i + 1)}><b>${E(r[0])}</b><p>${E(r[1])}</p></div>`).join("")}</div>`;
      }
      case "steps":
        return `<div class="tq-steps">${it.map((x, i) => `<div ${a(i + 1)}><i>${i + 1}</i>${E(x)}</div>`).join("")}</div>`;
      case "cycle": {
        const n = Math.max(1, it.length), R = 170, cx = 280, cy = 215;
        const pos = it.map((_, i) => { const ang = -Math.PI / 2 + 2 * Math.PI * i / n; return [cx + R * 1.18 * Math.cos(ang), cy + R * Math.sin(ang)]; });
        return `<div class="tq-cycle"><svg viewBox="0 0 560 430"><defs><marker id="tqar" markerWidth="10" markerHeight="10" refX="6" refY="5" orient="auto"><path d="M0,0 L10,5 L0,10z" fill="${d.accent}"/></marker></defs><ellipse cx="${cx}" cy="${cy}" rx="${R * 1.18}" ry="${R}" fill="none" stroke="${d.accent}" stroke-width="4" stroke-dasharray="14 10" marker-end="url(#tqar)"/></svg>${it.map((x, i) => `<div ${a(i + 1)} style="left:${pos[i][0]}px;top:${pos[i][1]}px">${E(x)}</div>`).join("")}</div>`;
      }
      case "table": case "results": {
        const h = ex.head || [], rows = ex.rows || [];
        return `<table class="tq-tbl"><tr>${h.map(x => `<th>${E(x)}</th>`).join("")}</tr>${rows.map((r, i) => `<tr ${a(i + 1)}>${r.map(c => `<td>${E(c)}</td>`).join("")}</tr>`).join("")}</table>${it.length ? `<div style="margin-top:14px">${ul(it)}</div>` : ""}`;
      }
      case "chart": {
        const L = ex.labels || [], V = (ex.values || []).map(Number), M = Math.max(1, ...V.filter(x => !isNaN(x)));
        return `<div class="tq-chart" style="margin-bottom:46px">${L.map((l, i) => `<div ${a(i + 1, "an-grow")}><span class="v">${E(V[i])}</span><div class="bar" style="height:${Math.max(2, 82 * (V[i] || 0) / M)}%"></div><span class="l">${E(l)}</span></div>`).join("")}</div>${it.length ? ul(it) : ""}`;
      }
      case "formula":
        return `<div class="tq-formula ${"tq-a " + A}" data-st="1">${E(ex.formula || it[0] || "")}</div>${ul(ex.formula ? it.filter(x => x !== ex.formula) : it.slice(1), "tq-dense")}`;
      case "code":
        return `<div class="tq-code tq-a ${A}" data-st="1">${hlCode(ex.code || "")}</div>${it.length ? `<div style="margin-top:12px">${ul(it, "tq-dense")}</div>` : ""}`;
      case "terms":
        return `<div class="tq-terms">${it.map((x, i) => { const m = String(x).split(/\s+[—–-]\s+|:\s+/); return `<div ${a(i + 1)}><b>${E(m[0])}</b>${E(m.slice(1).join(" – "))}</div>`; }).join("")}</div>`;
      case "problem":
        return `<div class="tq-problem tq-a ${A}" data-st="1">${E(it[0] || ex.text || "")}</div>${it.length > 1 ? ul(it.slice(1), "tq-dense") : ""}`;
      case "case":
        return `<div class="tq-card tq-a ${A}" data-st="1" style="margin-bottom:16px;border-left:10px solid var(--ac)"><h3>📋 Vaziyat</h3>${E(ex.text || "")}</div>${ul(it, "tq-dense")}`;
      case "compare": case "twocol": {
        let A1 = ex.ai, B1 = ex.bi, ta = ex.a, tb = ex.b;
        if (!A1) { const h = Math.ceil(it.length / 2); A1 = it.slice(0, h); B1 = it.slice(h); }
        return `<div class="tq-grid2"><div class="tq-card tq-a ${A}" data-st="1" style="border-top:8px solid var(--pr)">${ta ? `<h3>${E(ta)}</h3>` : ""}<ul>${(A1 || []).map(x => `<li>${E(x)}</li>`).join("")}</ul></div><div class="tq-card tq-a ${A}" data-st="2" style="border-top:8px solid var(--ac)">${tb ? `<h3>${E(tb)}</h3>` : ""}<ul>${(B1 || []).map(x => `<li>${E(x)}</li>`).join("")}</ul></div></div>`;
      }
      case "image":
        return `<div class="tq-img"><div class="ph tq-a ${A}" data-st="1">${ex.src ? `<img src="${E(ex.src)}" alt="">` : (ex.icon || "🖼")}</div><div>${ul(it)}</div></div>`;
      case "safety":
        return ul(it, "tq-warn");
      case "game":
        return `<div class="tg" data-game="1">${gameShell(ex)}</div>`;
      default:
        return ul(it, it.length > 5 || it.join("").length > 420 ? "tq-dense" : "");
    }
  }

  const SUBJ_ART = { umumiy: ["💡", "📚", "🎯", "✨"], matematika: ["📐", "➗", "📊", "🔢"], informatika: ["🖥", "⌨", "🌐", "🤖"], fizika: ["🔭", "⚡", "🧲", "🚀"], kimyo: ["🧪", "🔬", "⚛", "💧"], biologiya: ["🌱", "🔬", "🦋", "🫀"], tarix: ["📜", "🏺", "🗺", "⚔"], til: ["📖", "🖋", "💬", "📚"], iqtisodiyot: ["💰", "📊", "🏦", "🌐"], pedagogika: ["🎓", "💡", "👥", "📚"], huquq: ["📜", "🏛", "🔏", "👥"], tibbiyot: ["🩺", "💊", "🫀", "🔬"], muhandislik: ["🔧", "🏗", "📐", "⚡"], geografiya: ["🗺", "🏔", "🌊", "🌿"], sanat: ["🎵", "🖌", "🎭", "📷"], chet_tili: ["💬", "🌐", "📖", "✈"], raqamli_etika: ["🔐", "🌐", "🤝", "💡"] };
  function heroArt(deck, s) {
    const ex = s.extra || {}, pool = SUBJ_ART[deck.subject] || SUBJ_ART.umumiy;
    const icon = deck.subjectIcon && !/^[◈∑]$/.test(deck.subjectIcon) ? deck.subjectIcon : pool[0];
    return `<div class="tq-art"><div class="ring"></div><div class="orb">${ex.image ? `<img src="${E(ex.image)}" alt="">` : `<b>${E(icon)}</b>`}</div>${pool.map(x => `<div class="bub">${E(x)}</div>`).join("")}</div>`;
  }
  function slideHtml(deck, s, i, opt) {
    opt = opt || {};
    const d = deck._design, [W, H] = SIZE[deck.aspect] || SIZE["16:9"];
    const an = (s.anim || (deck.anim && deck.anim.type) || "up");
    const A = "an-" + an;
    const big = ["title", "section", "thanks"].includes(s.type);
    const ex = s.extra || {};
    let inner;
    if (s.type === "title") {
      const dt = ex.date || "";
      inner = `<div class="tq-hero"><div>${(deck.subjectIcon || ex.subtitle) ? `<span class="tq-chip tq-a ${A}" data-st="0">${E(deck.subjectIcon || "")} ${E(ex.subtitle || "")}</span>` : ""}
        <h2 class="tq-a ${A}" data-st="0">${E(s.title)}</h2><div class="tq-line tq-a ${A}" data-st="1"></div>
        <div class="tq-sub tq-a ${A}" data-st="1">${E(ex.author || deck.author || "")}${ex.org ? "<br><small>" + E(ex.org) + "</small>" : ""}${dt ? "<br><small>" + E(dt) + "</small>" : ""}</div>
        ${(s.items || []).length ? `<div class="tq-sub tq-a ${A}" data-st="2" style="margin-top:14px">${s.items.map(E).join("<br>")}</div>` : ""}</div>
        <div class="tq-a an-zoom" data-st="0">${heroArt(deck, s)}</div></div>`;
    } else if (big) {
      inner = `<div class="tq-body tq-center" style="display:flex;flex-direction:column">${s.type === "title" && deck.subjectIcon ? `<span class="tq-chip tq-a ${A}" data-st="0">${E(deck.subjectIcon)} ${E(ex.subtitle || "")}</span>` : (ex.subtitle && s.type === "title" ? `<span class="tq-chip tq-a ${A}" data-st="0">${E(ex.subtitle)}</span>` : "")}
        <h2 class="tq-a ${A}" data-st="0">${E(s.title)}</h2>${s.type !== "title" && ex.subtitle ? `<div class="tq-sub tq-a ${A}" data-st="1">${E(ex.subtitle)}</div>` : ""}
        ${s.type === "title" ? `<div class="tq-sub tq-a ${A}" data-st="1" style="margin-top:24px">${E(ex.author || deck.author || "")}${ex.org ? "<br><small>" + E(ex.org) + "</small>" : ""}</div>` : ""}
        ${(s.items || []).length ? `<div class="tq-sub tq-a ${A}" data-st="2">${s.items.map(E).join("<br>")}</div>` : ""}</div>`;
    } else {
      const b = bodyHtml(s, d, A);
      const hic = s.type === "game" ? "" : (s.icon || ({ agenda: "🗂", goals: "🎯", terms: "🔑", problem: "❓", case: "🧩", summary: "✅", questions: "💬", homework: "📝", refs: "📚", timeline: "⏳", steps: "🪜", compare: "⚖", quote: "❝", safety: "⚠", equipment: "🧰", results: "📊", reflection: "🪞", table: "📋", chart: "📊", formula: "∑", code: "⌨", image: "🖼", cycle: "🔄" })[s.type] || "");
      inner = `<h2 class="tq-a ${A}" data-st="0">${hic ? `<span class="tq-hic">${E(hic)}</span>` : ""}${E(s.title)}</h2><div class="tq-body">${b}</div>`;
    }
    const o = deck.opts || {}, N = deck.slides.length;
    const foot = big ? "" : `<div class="tq-foot"><span>${E(o.footer || "")}</span><span>${o.numbers !== false ? (i + 1) + " / " + N : ""}</span></div>`;
    const prog = o.progress !== false && !big ? `<div class="tq-prog" style="width:${((i + 1) / N * 100).toFixed(2)}%"></div>` : "";
    const cls = `tq-slide ${big ? "tq-center " : ""}${s.type === "thanks" ? "tq-thanks " : ""}${opt.allOn ? "tq-noanim " : ""}`;
    return `<div class="${cls}${d.head ? " hs" + d.head : ""}" data-type="${s.type}" style="${vars(d, deck)};width:${W}px;height:${H}px">${deco(d, big, W, H)}${inner}${foot}${prog}</div>`;
  }

  /* ------------------------------------------------------------------ o‘yinlar */
  function gameShell(ex) {
    return `<div class="tg-head"><span class="tg-tag">🎮 ${E(ex.name || "O‘yin")}</span><span class="tg-tag" style="background:var(--pr);color:var(--onpr)">⏱ ${E(ex.min || 10)} daq.</span>${ex.bloom ? `<span class="tg-tag" style="background:var(--sf);color:var(--tx)">Bloom: ${E(ex.bloom)}</span>` : ""}<span class="tg-desc">${E(ex.desc || "")}</span></div><div class="tg-area" style="flex:1;display:flex;flex-direction:column;gap:12px;min-height:0"></div>`;
  }
  function timerEl(sec, onEnd) {
    const el = document.createElement("span"); el.className = "tg-timer"; let left = sec, h = null;
    const draw = () => { el.textContent = "⏱ " + Math.floor(left / 60) + ":" + String(left % 60).padStart(2, "0"); el.classList.toggle("low", left <= 5); };
    draw();
    return { el, start() { clearInterval(h); h = setInterval(() => { left--; draw(); if (left <= 0) { clearInterval(h); onEnd && onEnd(); } }, 1000); }, stop() { clearInterval(h); }, reset(s) { clearInterval(h); left = s || sec; draw(); } };
  }
  const G = {};
  const quizCore = (ar, d, timed) => {
    const items = d.items || []; let k = 0, score = 0;
    const draw = () => {
      if (k >= items.length) { ar.innerHTML = `<div class="tg-q" style="text-align:center">🏆 Natija: <span class="tg-score">${score} / ${items.length}</span></div><div class="tg-row"><button class="tg-btn" data-r>Qaytadan</button></div>`; ar.querySelector("[data-r]").onclick = () => { k = 0; score = 0; draw(); }; return; }
      const q = items[k];
      ar.innerHTML = `<div class="tg-row"><b>Savol ${k + 1}/${items.length}</b><span class="tg-sp"></span><span class="tg-score">Ball: ${score}</span></div><div class="tg-q">${E(q.q)}</div><div class="tg-opts">${q.o.map((o, i) => `<button class="tg-opt" data-i="${i}"><b>${"ABCD"[i]}</b>${E(o)}</button>`).join("")}</div><div class="tg-row"><span class="tg-msg"></span><span class="tg-sp"></span><button class="tg-btn" data-n disabled>Keyingisi →</button></div>`;
      let tm = null, done = false;
      const fin = i => {
        if (done) return; done = true; tm && tm.stop();
        ar.querySelectorAll(".tg-opt").forEach(b => { b.disabled = true; if (+b.dataset.i === q.a) b.classList.add("ok"); else if (+b.dataset.i === i) b.classList.add("bad"); });
        const m = ar.querySelector(".tg-msg"); if (i === q.a) { score++; m.textContent = "✓ To‘g‘ri!"; m.className = "tg-msg ok"; } else { m.textContent = i == null ? "⏱ Vaqt tugadi" : "✗ Noto‘g‘ri"; m.className = "tg-msg bad"; }
        ar.querySelector("[data-n]").disabled = false;
      };
      if (timed) { tm = timerEl(timed, () => fin(null)); ar.querySelector(".tg-row").appendChild(tm.el); tm.start(); }
      ar.querySelectorAll(".tg-opt").forEach(b => b.onclick = () => fin(+b.dataset.i));
      ar.querySelector("[data-n]").onclick = () => { k++; draw(); };
    };
    draw();
  };
  G.quiz = (ar, d) => quizCore(ar, d, 0);
  G.quiz_timer = (ar, d) => quizCore(ar, d, d.sec || 20);
  G.tf = (ar, d) => {
    const items = d.items || []; let k = 0, score = 0;
    const draw = () => {
      if (k >= items.length) { ar.innerHTML = `<div class="tg-q" style="text-align:center">🏆 ${score} / ${items.length}</div>`; return; }
      const q = items[k];
      ar.innerHTML = `<div class="tg-row"><b>${k + 1}/${items.length}</b><span class="tg-sp"></span><span class="tg-score">Ball: ${score}</span></div><div class="tg-q">${E(q.s)}</div><div class="tg-opts"><button class="tg-opt" data-v="1" style="text-align:center;font-size:1.2em">✓ Rost</button><button class="tg-opt" data-v="0" style="text-align:center;font-size:1.2em">✗ Yolg‘on</button></div><div class="tg-row"><span class="tg-msg"></span><span class="tg-sp"></span><button class="tg-btn" data-n disabled>Keyingisi →</button></div>`;
      ar.querySelectorAll(".tg-opt").forEach(b => b.onclick = () => {
        const v = b.dataset.v === "1", ok = v === !!q.a; if (ok) score++;
        ar.querySelectorAll(".tg-opt").forEach(x => { x.disabled = true; x.classList.add((x.dataset.v === "1") === !!q.a ? "ok" : "bad"); });
        const m = ar.querySelector(".tg-msg"); m.className = "tg-msg " + (ok ? "ok" : "bad"); m.textContent = (ok ? "✓ To‘g‘ri. " : "✗ Xato. ") + (q.why || "");
        ar.querySelector("[data-n]").disabled = false;
      });
      ar.querySelector("[data-n]").onclick = () => { k++; draw(); };
    };
    draw();
  };
  G.match = (ar, d) => {
    const P = (d.pairs || []).map((p, i) => ({ i, a: p[0], b: p[1] }));
    const L = shuffle(P), R = shuffle(P); let sel = null, ok = 0;
    ar.innerHTML = `<div class="tg-cols"><div>${L.map(p => `<div class="tg-it" data-l="${p.i}">${E(p.a)}</div>`).join("")}</div><div>${R.map(p => `<div class="tg-it" data-r="${p.i}">${E(p.b)}</div>`).join("")}</div></div><div class="tg-row"><span class="tg-msg"></span></div>`;
    const msg = ar.querySelector(".tg-msg");
    ar.querySelectorAll("[data-l]").forEach(el => el.onclick = () => { if (el.classList.contains("ok")) return; ar.querySelectorAll("[data-l]").forEach(x => x.classList.remove("sel")); el.classList.add("sel"); sel = el; });
    ar.querySelectorAll("[data-r]").forEach(el => el.onclick = () => {
      if (!sel || el.classList.contains("ok")) return;
      if (sel.dataset.l === el.dataset.r) { sel.classList.add("ok"); el.classList.add("ok"); sel.classList.remove("sel"); sel = null; ok++; msg.className = "tg-msg ok"; msg.textContent = ok === P.length ? "🏆 Barcha juftliklar topildi!" : "✓ To‘g‘ri"; }
      else { el.classList.add("bad"); setTimeout(() => el.classList.remove("bad"), 600); msg.className = "tg-msg bad"; msg.textContent = "✗ Yana urinib ko‘ring"; }
    });
  };
  G.memory = (ar, d) => {
    const cards = shuffle((d.pairs || []).slice(0, 6).flatMap((p, i) => [{ i, t: p[0] }, { i, t: p[1] }]));
    let open = [], found = 0, moves = 0;
    ar.innerHTML = `<div class="tg-mem">${cards.map((c, k) => `<div class="tg-card" data-k="${k}"><div><div class="f">?</div><div class="b">${E(c.t)}</div></div></div>`).join("")}</div><div class="tg-row"><span class="tg-msg"></span><span class="tg-sp"></span><span class="tg-score">Yurishlar: <b data-m>0</b></span></div>`;
    ar.querySelectorAll(".tg-card").forEach(el => el.onclick = () => {
      if (el.classList.contains("open") || open.length === 2) return;
      el.classList.add("open"); open.push(el);
      if (open.length === 2) {
        moves++; ar.querySelector("[data-m]").textContent = moves;
        const [x, y] = open;
        if (cards[x.dataset.k].i === cards[y.dataset.k].i) { x.classList.add("done"); y.classList.add("done"); open = []; found++; if (found * 2 === cards.length) { const m = ar.querySelector(".tg-msg"); m.className = "tg-msg ok"; m.textContent = "🏆 Hammasi topildi!"; } }
        else setTimeout(() => { x.classList.remove("open"); y.classList.remove("open"); open = []; }, 1000);
      }
    });
  };
  G.fill = (ar, d) => {
    const items = d.items || []; let k = 0;
    const draw = () => {
      const q = items[k]; if (!q) return;
      ar.innerHTML = `<div class="tg-row"><b>${k + 1}/${items.length}</b></div><div class="tg-q">${E(q.s).replace("_____", '<span class="tg-blank" data-b>?</span>')}</div><div class="tg-row"><input class="tg-in" placeholder="Javobingiz…" data-in><button class="tg-btn ghost" data-c>Tekshirish</button><button class="tg-btn ghost" data-s>Javobni ko‘rsatish</button><button class="tg-btn" data-n ${k + 1 >= items.length ? "disabled" : ""}>Keyingisi →</button></div><span class="tg-msg"></span>`;
      const show = () => { ar.querySelector("[data-b]").textContent = q.a; };
      ar.querySelector("[data-s]").onclick = show;
      ar.querySelector("[data-c]").onclick = () => { const v = ar.querySelector("[data-in]").value.trim().toLowerCase(), m = ar.querySelector(".tg-msg"); const ok = v && v === String(q.a).toLowerCase(); m.className = "tg-msg " + (ok ? "ok" : "bad"); m.textContent = ok ? "✓ To‘g‘ri!" : "✗ Yana o‘ylab ko‘ring"; if (ok) show(); };
      ar.querySelector("[data-n]").onclick = () => { k++; draw(); };
      ar.querySelector("[data-in]").addEventListener("keydown", e => e.stopPropagation());
    };
    draw();
  };
  G.order = (ar, d) => {
    const right = d.items || []; let cur = shuffle(right.map((t, i) => ({ t, i })));
    if (cur.length > 1 && cur.every((x, i) => x.i === i)) cur.reverse();
    const draw = (chk) => {
      ar.innerHTML = `<div class="tg-ord">${cur.map((x, k) => `<div class="${chk ? (x.i === k ? "ok" : "bad") : ""}"><button data-u="${k}">↑</button><button data-d="${k}">↓</button><span>${E(x.t)}</span></div>`).join("")}</div><div class="tg-row"><button class="tg-btn" data-c>Tekshirish</button><button class="tg-btn ghost" data-s>To‘g‘ri tartib</button><span class="tg-msg"></span></div>`;
      ar.querySelectorAll("[data-u]").forEach(b => b.onclick = () => { const k = +b.dataset.u; if (k > 0) { [cur[k - 1], cur[k]] = [cur[k], cur[k - 1]]; draw(); } });
      ar.querySelectorAll("[data-d]").forEach(b => b.onclick = () => { const k = +b.dataset.d; if (k < cur.length - 1) { [cur[k + 1], cur[k]] = [cur[k], cur[k + 1]]; draw(); } });
      ar.querySelector("[data-c]").onclick = () => { draw(true); const ok = cur.every((x, i) => x.i === i), m = ar.querySelector(".tg-msg"); m.className = "tg-msg " + (ok ? "ok" : "bad"); m.textContent = ok ? "🏆 To‘g‘ri tartib!" : "✗ Qizil bandlarni o‘zgartiring"; };
      ar.querySelector("[data-s]").onclick = () => { cur.sort((a, b) => a.i - b.i); draw(true); };
    };
    draw();
  };
  G.wheel = (ar, d, dd) => {
    const items = (d.items || []).slice(0, 12); const n = Math.max(2, items.length), cols = [dd.primary, dd.accent, "#f59e0b", "#10b981", "#8b5cf6", "#ef4444"];
    let rot = 0, used = new Set();
    const seg = items.map((q, i) => { const a0 = 2 * Math.PI * i / n - Math.PI / 2, a1 = 2 * Math.PI * (i + 1) / n - Math.PI / 2, r = 190, c = 200; const x0 = c + r * Math.cos(a0), y0 = c + r * Math.sin(a0), x1 = c + r * Math.cos(a1), y1 = c + r * Math.sin(a1); const am = (a0 + a1) / 2; return `<path d="M${c},${c} L${x0},${y0} A${r},${r} 0 0 1 ${x1},${y1} Z" fill="${cols[i % cols.length]}" stroke="#fff" stroke-width="3"/><text x="${c + 120 * Math.cos(am)}" y="${c + 120 * Math.sin(am)}" fill="#fff" font-size="30" font-weight="800" text-anchor="middle" dominant-baseline="middle">${i + 1}</text>`; }).join("");
    ar.innerHTML = `<div class="tg-wheel"><div class="w"><div class="ptr"></div><svg viewBox="0 0 400 400">${seg}<circle cx="200" cy="200" r="26" fill="#fff" stroke="#0002" stroke-width="3"/></svg></div><div style="flex:1;display:flex;flex-direction:column;gap:14px"><button class="tg-btn" data-s style="font-size:1.1em">🎡 Aylantirish</button><div class="tg-q" data-q style="min-height:120px">G‘ildirakni aylantiring – tasodifiy savol tanlanadi.</div></div></div>`;
    const svg = ar.querySelector("svg");
    ar.querySelector("[data-s]").onclick = () => {
      let k = Math.floor(Math.random() * n); if (used.size < n) while (used.has(k)) k = (k + 1) % n; used.add(k);
      const target = 360 - (360 / n) * (k + .5);
      rot = rot - (rot % 360) + 360 * 5 + target; svg.style.transform = `rotate(${rot}deg)`;
      ar.querySelector("[data-q]").textContent = "…";
      setTimeout(() => { ar.querySelector("[data-q]").innerHTML = `<b>${k + 1}.</b> ${E(items[k] || "")}`; }, 4300);
    };
  };
  G.boxes = (ar, d) => {
    const items = (d.items || []).slice(0, 10);
    ar.innerHTML = `<div class="tg-boxes">${items.map((_, i) => `<div class="tg-box" data-i="${i}">${i + 1}</div>`).join("")}</div><div class="tg-q" data-q style="min-height:90px">Qutini tanlang 🎁</div>`;
    ar.querySelectorAll(".tg-box").forEach(b => b.onclick = () => { b.classList.add("used"); const q = ar.querySelector("[data-q]"); q.innerHTML = `🎁 <b>${+b.dataset.i + 1}.</b> ${E(items[+b.dataset.i])}`; q.animate([{ transform: "scale(.9)", opacity: 0 }, { transform: "none", opacity: 1 }], { duration: 400 }); });
  };
  G.blitz = (ar, d) => {
    const items = d.items || []; let k = -1; const sec = d.sec || 15; let tm = null;
    ar.innerHTML = `<div class="tg-row"><button class="tg-btn" data-s>▶ Boshlash</button><span class="tg-sp"></span><b data-k></b></div><div class="tg-q" data-q style="font-size:1.4em;min-height:200px;display:flex;align-items:center;justify-content:center;text-align:center">⚡ Blits-so‘rov: har savolga ${sec} soniya</div>`;
    const next = () => { k++; if (k >= items.length) { ar.querySelector("[data-q]").textContent = "🏁 Blits tugadi!"; tm && tm.stop(); return; } ar.querySelector("[data-k]").textContent = (k + 1) + "/" + items.length; ar.querySelector("[data-q]").textContent = items[k]; tm.reset(sec); tm.start(); };
    tm = timerEl(sec, () => next()); ar.querySelector(".tg-row").appendChild(tm.el);
    ar.querySelector("[data-s]").onclick = e => { e.target.textContent = "⏭ Keyingi"; next(); };
  };
  G.ladder = (ar, d) => {
    const items = (d.items || []).slice(0, 8); let k = 0;
    const draw = () => {
      ar.innerHTML = `<div class="tg-ladder"><div class="st">${items.map((_, i) => `<div class="${i < k ? "on" : ""}">${i < k ? "★ " : ""}${i + 1}-pog‘ona</div>`).join("")}</div><div style="flex:1;display:flex;flex-direction:column;gap:12px"><div class="tg-q">${k < items.length ? `<b>${k + 1}-pog‘ona:</b> ${E(items[k])}` : "🏆 Cho‘qqiga chiqildi!"}</div><div class="tg-row"><button class="tg-btn" data-ok ${k >= items.length ? "disabled" : ""}>✓ To‘g‘ri javob – yuqoriga</button><button class="tg-btn ghost" data-sk ${k >= items.length ? "disabled" : ""}>Boshqa savol</button><button class="tg-btn ghost" data-r>↺</button></div></div></div>`;
      ar.querySelector("[data-ok]").onclick = () => { k++; draw(); };
      ar.querySelector("[data-sk]").onclick = () => { items.push(items.splice(k, 1)[0]); draw(); };
      ar.querySelector("[data-r]").onclick = () => { k = 0; draw(); };
    };
    draw();
  };
  G.anagram = (ar, d) => {
    const items = d.items || []; let k = 0;
    const draw = () => {
      const q = items[k]; if (!q) return;
      let mix = shuffle(q.w.toUpperCase().replace(/\s+/g, "").split("")).join(""); if (mix === q.w.toUpperCase()) mix = mix.split("").reverse().join("");
      ar.innerHTML = `<div class="tg-row"><b>${k + 1}/${items.length}</b></div><div class="tg-letters">${mix.split("").map(c => `<span>${E(c)}</span>`).join("")}</div><div class="tg-q" style="font-size:.9em">💡 ${E(q.h)}</div><div class="tg-row"><button class="tg-btn ghost" data-s>Javob</button><span class="tg-msg" data-a></span><span class="tg-sp"></span><button class="tg-btn" data-n ${k + 1 >= items.length ? "disabled" : ""}>Keyingisi →</button></div>`;
      ar.querySelector("[data-s]").onclick = () => { const m = ar.querySelector("[data-a]"); m.className = "tg-msg ok"; m.textContent = q.w; };
      ar.querySelector("[data-n]").onclick = () => { k++; draw(); };
    };
    draw();
  };
  G.hangman = (ar, d) => {
    const items = d.items || []; let k = 0;
    const AB = "ABDEFGHIJKLMNOPQRSTUVXYZ".split("").concat(["O‘", "G‘", "SH", "CH"]);
    const draw = () => {
      const q = items[k]; if (!q) return; const W = q.w.toUpperCase(); const got = new Set(); let miss = 0;
      const render = () => {
        const done = W.split("").every(c => !/[A-ZА-ЯЎҚҒҲ]/.test(c) || got.has(c));
        ar.innerHTML = `<div class="tg-row"><b>${k + 1}/${items.length}</b><span class="tg-sp"></span><span class="tg-score">Xato: ${miss}</span></div><div class="tg-q" style="font-size:.9em">💡 ${E(q.h)}</div><div class="tg-letters">${W.split("").map(c => c === " " ? `<span style="background:transparent;border:0"></span>` : `<span>${!/[A-ZА-ЯЎҚҒҲ]/.test(c) || got.has(c) || miss >= 7 ? E(c) : ""}</span>`).join("")}</div>
          <div class="tg-kb">${"ABDEFGHIJKLMNOPQRSTUVXYZ".split("").map(c => `<button data-c="${c}" class="${got.has(c) ? (W.includes(c) ? "hit" : "miss") : ""}">${c}</button>`).join("")}</div>
          <div class="tg-row"><span class="tg-msg ${done ? "ok" : ""}">${done ? "🏆 Topildi!" : miss >= 7 ? "Javob: " + E(q.w) : ""}</span><span class="tg-sp"></span><button class="tg-btn" data-n ${k + 1 >= items.length ? "disabled" : ""}>Keyingisi →</button></div>`;
        ar.querySelectorAll("[data-c]").forEach(b => b.onclick = () => { const c = b.dataset.c; if (got.has(c)) return; got.add(c); if (!W.includes(c)) miss++; render(); });
        ar.querySelector("[data-n]").onclick = () => { k++; draw(); };
      };
      render();
    };
    void AB; draw();
  };
  G.categorize = (ar, d) => {
    const items = (d.items || []).map((x, i) => ({ t: x[0], c: x[1], i, u: null }));
    const draw = (chk) => {
      const col = c => items.filter(x => x.u === c).map(x => `<div class="tg-it ${chk ? (x.c === c ? "ok" : "bad") : ""}" data-i="${x.i}">${E(x.t)}</div>`).join("");
      ar.innerHTML = `<div class="tg-row" style="flex-wrap:wrap">${items.filter(x => x.u == null).map(x => `<div class="tg-it" data-i="${x.i}" style="margin:0">${E(x.t)}</div>`).join("") || '<span class="tg-desc">Hammasi joylandi</span>'}</div>
        <div class="tg-cols" style="flex:1"><div class="tg-card" style="cursor:default"><h3 class="tg-tag">${E(d.a)}</h3>${col(0)}</div><div class="tg-card" style="cursor:default"><h3 class="tg-tag" style="background:var(--pr);color:var(--onpr)">${E(d.b)}</h3>${col(1)}</div></div>
        <div class="tg-row"><span class="tg-desc">Elementni bosing: toifa ketma-ket almashadi.</span><span class="tg-sp"></span><button class="tg-btn" data-c>Tekshirish</button></div>`;
      ar.querySelectorAll("[data-i]").forEach(el => el.onclick = () => { const x = items[+el.dataset.i]; x.u = x.u == null ? 0 : x.u === 0 ? 1 : null; draw(); });
      ar.querySelector("[data-c]").onclick = () => draw(true);
    };
    draw();
  };
  const edit = (ph, txt) => `<div class="tg-ed" contenteditable="true" data-ph="${E(ph)}">${E(txt || "")}</div>`;
  G.venn = (ar, d) => {
    ar.innerHTML = `<div class="tg-venn"><div class="c a"><h4>${E(d.a)}</h4>${edit("Farqi…")}${edit("")}</div><div class="c b"><h4>${E(d.b)}</h4>${edit("Farqi…")}${edit("")}</div><div class="mid"><b>Umumiy</b>${edit("")}${edit("")}</div></div><div class="tg-desc">Maydonlarga bosib yozing – talabalar javoblarini kiritish uchun.</div>`;
  };
  G.debate = (ar, d) => {
    const tm = timerEl(120);
    ar.innerHTML = `<div class="tg-q">🗣 Tezis: ${E(d.thesis || "")}</div><div class="tg-cols" style="flex:1"><div class="tg-card"><h3 style="color:#16a34a">👍 PRO (tarafdor)</h3><div data-l="p"></div><div class="tg-row"><input class="tg-in" data-i="p" placeholder="Dalil…"><button class="tg-btn" data-a="p">+</button></div></div><div class="tg-card"><h3 style="color:#dc2626">👎 CONTRA (qarshi)</h3><div data-l="c"></div><div class="tg-row"><input class="tg-in" data-i="c" placeholder="Dalil…"><button class="tg-btn" data-a="c">+</button></div></div></div><div class="tg-row" data-t><button class="tg-btn ghost" data-st>⏱ 2 daqiqa nutq</button></div>`;
    ar.querySelector("[data-t]").appendChild(tm.el);
    ar.querySelector("[data-st]").onclick = () => { tm.reset(120); tm.start(); };
    ar.querySelectorAll("[data-i]").forEach(i => i.addEventListener("keydown", e => { e.stopPropagation(); if (e.key === "Enter") ar.querySelector(`[data-a="${i.dataset.i}"]`).click(); }));
    ar.querySelectorAll("[data-a]").forEach(b => b.onclick = () => { const i = ar.querySelector(`[data-i="${b.dataset.a}"]`); if (!i.value.trim()) return; const el = document.createElement("div"); el.className = "tg-it"; el.textContent = i.value.trim(); ar.querySelector(`[data-l="${b.dataset.a}"]`).appendChild(el); i.value = ""; });
  };
  G.cluster = (ar, d) => {
    const nodes = (d.items || []).slice(0, 10);
    const draw = () => {
      const n = nodes.length, cx = 50, cy = 50;
      const pos = nodes.map((_, i) => { const a = -Math.PI / 2 + 2 * Math.PI * i / Math.max(1, n); return [cx + 38 * Math.cos(a), cy + 38 * Math.sin(a)]; });
      ar.innerHTML = `<div class="tg-cl"><svg viewBox="0 0 100 100" preserveAspectRatio="none">${pos.map(p => `<line x1="50" y1="50" x2="${p[0]}" y2="${p[1]}" stroke="var(--ac)" stroke-width=".5" stroke-dasharray="1.5 1"/>`).join("")}</svg><div class="n c0" style="left:50%;top:50%">${E(d.center)}</div>${nodes.map((t, i) => `<div class="n" style="left:${pos[i][0]}%;top:${pos[i][1]}%">${E(t)}</div>`).join("")}</div><div class="tg-row"><input class="tg-in" placeholder="Yangi tushuncha qo‘shish…"><button class="tg-btn">+ Qo‘shish</button></div>`;
      const inp = ar.querySelector(".tg-in"); inp.addEventListener("keydown", e => { e.stopPropagation(); if (e.key === "Enter") add(); });
      const add = () => { if (inp.value.trim() && nodes.length < 14) { nodes.push(inp.value.trim()); draw(); } };
      ar.querySelector(".tg-row .tg-btn").onclick = add;
    };
    draw();
  };
  G.kwl = (ar, d) => { ar.innerHTML = `<div class="tg-kwl">${(d.cols || ["Bilaman", "Bilishni xohlayman", "Bildim"]).map((c, i) => `<div><h4>${["📗", "❓", "✅"][i]} ${E(c)}</h4>${edit("")}</div>`).join("")}</div>`; };
  G.insert = (ar, d) => {
    const M = d.marks || ["✓", "+", "−", "?"];
    ar.innerHTML = `<table class="tq-tbl tg-ins"><tr><th>Fikr</th>${M.map(m => `<th style="text-align:center">${m}</th>`).join("")}</tr>${(d.items || []).map((x, i) => `<tr><td>${E(x)}</td>${M.map((m, j) => `<td class="m" data-r="${i}" data-c="${j}"></td>`).join("")}</tr>`).join("")}</table><div class="tg-desc">✓ bilardim · + yangi ma’lumot · − boshqacha o‘ylardim · ? savolim bor</div>`;
    ar.querySelectorAll("td.m").forEach(td => td.onclick = () => { ar.querySelectorAll(`td.m[data-r="${td.dataset.r}"]`).forEach(x => { x.classList.remove("on"); x.textContent = ""; }); td.classList.add("on"); td.textContent = M[+td.dataset.c]; });
  };
  G.fishbone = (ar, d) => {
    const it = (d.items || []).slice(0, 6);
    const bones = it.map((t, i) => { const x = 140 + Math.floor(i / 2) * 230, up = i % 2 === 0; return `<line x1="${x}" y1="${up ? 50 : 310}" x2="${x + 90}" y2="180" stroke="var(--pr)" stroke-width="5"/><foreignObject x="${x - 70}" y="${up ? 0 : 312}" width="230" height="48"><div xmlns="http://www.w3.org/1999/xhtml" contenteditable="true" style="font-size:17px;text-align:center;background:var(--sf);border-radius:8px;padding:3px;outline:none">${E(t)}</div></foreignObject>`; }).join("");
    ar.innerHTML = `<div class="tg-fish"><svg viewBox="0 0 1000 360"><line x1="60" y1="180" x2="820" y2="180" stroke="var(--pr)" stroke-width="8"/><path d="M820 120 L960 180 L820 240 Z" fill="var(--ac)"/><path d="M60 180 L10 130 L10 230 Z" fill="var(--pr)"/>${bones}<foreignObject x="822" y="150" width="130" height="60"><div xmlns="http://www.w3.org/1999/xhtml" contenteditable="true" style="font-size:15px;font-weight:800;color:#fff;outline:none;text-align:center">${E(d.head || "Muammo")}</div></foreignObject></svg></div><div class="tg-desc">Matnlarni bosib tahrirlang: suyaklar – sabablar, bosh – muammo.</div>`;
  };
  G.hats = (ar, d) => {
    const tm = timerEl(180);
    ar.innerHTML = `<div class="tg-hats">${(d.hats || []).map((h, i) => `<div class="tg-hat" data-i="${i}"><i style="background:${h[0]}"></i><div><b>${E(h[1])} qalpoq</b><br>${E(h[2])}</div></div>`).join("")}</div><div class="tg-row" data-t><span class="tg-desc">Qalpoqni tanlang – guruh 3 daqiqa shu nuqtai nazardan gapiradi.</span><span class="tg-sp"></span></div>`;
    ar.querySelector("[data-t]").appendChild(tm.el);
    ar.querySelectorAll(".tg-hat").forEach(h => h.onclick = () => { ar.querySelectorAll(".tg-hat").forEach(x => x.classList.remove("on")); h.classList.add("on"); tm.reset(180); tm.start(); });
  };
  G.case = (ar, d) => {
    const tm = timerEl(600);
    ar.innerHTML = `<div class="tg-q" style="font-weight:500">📋 ${E(d.text || "")}</div><div class="tg-cols">${(d.items || []).map((q, i) => `<div><b>${i + 1}. ${E(q)}</b>${edit("")}</div>`).join("")}</div><div class="tg-row" data-t><button class="tg-btn ghost" data-s>⏱ 10 daqiqa guruh ishi</button></div>`;
    ar.querySelector("[data-t]").appendChild(tm.el); ar.querySelector("[data-s]").onclick = () => { tm.reset(600); tm.start(); };
  };
  G.steps_game = (ar, d, dd, ex) => {
    const st = (ex && ex.steps) || d.items || []; let k = 0; const tm = timerEl(((ex && ex.min) || 10) * 60);
    const draw = () => {
      ar.innerHTML = `<div class="tq-steps">${st.map((s, i) => `<div style="${i === k ? "box-shadow:0 0 0 4px var(--ac)" : i < k ? "opacity:.5" : ""}"><i>${i + 1}</i>${E(s)}</div>`).join("")}</div><div class="tg-row" data-t><button class="tg-btn ghost" data-p>← Oldingi</button><button class="tg-btn" data-n>Keyingi bosqich →</button><span class="tg-sp"></span><button class="tg-btn ghost" data-s>⏱ Boshlash</button></div>`;
      ar.querySelector("[data-t]").appendChild(tm.el);
      ar.querySelector("[data-n]").onclick = () => { k = Math.min(st.length - 1, k + 1); draw(); };
      ar.querySelector("[data-p]").onclick = () => { k = Math.max(0, k - 1); draw(); };
      ar.querySelector("[data-s]").onclick = () => tm.start();
    };
    draw();
  };

  function bindGames(el, deck) {
    el.querySelectorAll("[data-game]").forEach(g => {
      const sl = g.closest(".tq-slide"); const idx = +(sl && sl.dataset.idx);
      const s = deck.slides[idx]; if (!s || !s.extra) return;
      const ar = g.querySelector(".tg-area"); const ex = s.extra, f = G[ex.engine] || G.steps_game;
      try { f(ar, JSON.parse(JSON.stringify(ex.data || {})), deck._design, ex); } catch (e) { ar.textContent = "O‘yin ma’lumoti noto‘g‘ri: " + e.message; }
      ar.addEventListener("keydown", e => { if (e.target.isContentEditable || e.target.tagName === "INPUT") e.stopPropagation(); });
    });
  }

  /* ------------------------------------------------------------------ statik chizish (eskiz, muharrir) */
  function renderInto(host, deck, i, opt) {
    opt = opt || {};
    const [W, H] = SIZE[deck.aspect] || SIZE["16:9"];
    host.innerHTML = slideHtml(deck, deck.slides[i], i, { allOn: true });
    const sl = host.firstElementChild; sl.dataset.idx = i;
    const scale = (opt.width || host.clientWidth || 320) / W;
    sl.style.transform = `scale(${scale})`;
    host.style.height = (H * scale) + "px";
    host.classList.add("tq-thumb");
    if (opt.interactive) bindGames(host, deck);
    return sl;
  }

  /* ------------------------------------------------------------------ namoyish rejimi */
  function present(deck, opt) {
    opt = opt || {};
    ensureCss();
    const [W, H] = SIZE[deck.aspect] || SIZE["16:9"];
    const root = document.createElement("div"); root.className = "tqp ui"; root.tabIndex = 0;
    root.innerHTML = `<div class="tqp-stage"></div><canvas class="tqp-draw"></canvas><div class="tqp-laser"></div><div class="tqp-black"></div><div class="tqp-grid"></div><div class="tqp-notes"></div><div class="tqp-cap"></div><div class="tqp-rec">● REC</div>
      <div class="tqp-bar"><button data-a="prev" title="Oldingi (←)">◀</button><span class="cnt"></span><button data-a="next" title="Keyingi (→, bo‘sh joy)">▶</button><span class="cnt" data-tm>00:00</span>
      <button data-a="notes" title="Izohlar (N)">🗒</button><button data-a="laser" title="Lazer (L)">🔴</button><button data-a="draw" title="Chizish (D)">🖊</button><button data-a="clear" title="Chizmani tozalash (C)">⌫</button>
      <button data-a="grid" title="Barcha slaydlar (G)">▦</button><button data-a="black" title="Qora ekran (B)">◼</button><button data-a="auto" title="Avtoijro (A)">⏯</button><button data-a="fs" title="To‘liq ekran (F)">⛶</button><button data-a="close" title="Yopish (Esc)">✕</button></div>`;
    document.body.appendChild(root);
    const stage = root.querySelector(".tqp-stage"), cv = root.querySelector(".tqp-draw"), ctx = cv.getContext("2d");
    let cur = opt.start || 0, step = 0, maxStep = 0, auto = !!opt.auto, autoH = null, t0 = Date.now(), closed = false;
    const mode = opt.auto ? "auto" : ((deck.anim && deck.anim.mode) || "click");
    const fit = () => {
      const sw = innerWidth, sh = innerHeight, sc = Math.min(sw / W, sh / H);
      stage.style.width = W * sc + "px"; stage.style.height = H * sc + "px";
      const sc0 = stage.firstElementChild; if (sc0) sc0.style.transform = `scale(${sc})`;
      cv.width = sw; cv.height = sh;
    };
    const reveal = () => {
      const sl = stage.querySelector(".tq-slide"); if (!sl) return;
      sl.querySelectorAll(".tq-a").forEach(el => { const st = +el.dataset.st || 0; if (st <= step && !el.classList.contains("on")) { el.classList.add("on"); } });
      root.querySelector(".tqp-cap").textContent = capText();
    };
    const capText = () => {
      if (!opt.captions) return "";
      const s = deck.slides[cur]; const parts = (s.notes || "").split(/(?<=[.!?])\s+/).filter(Boolean);
      if (!parts.length) return "";
      const k = Math.min(parts.length - 1, Math.floor(step / Math.max(1, maxStep + 1) * parts.length));
      return parts[k];
    };
    const show = (i, back) => {
      cur = Math.max(0, Math.min(deck.slides.length - 1, i));
      const s = deck.slides[cur];
      stage.innerHTML = `<div class="tqp-sc" style="width:${W}px;height:${H}px">${slideHtml(deck, s, cur, {})}</div>`;
      const sl = stage.querySelector(".tq-slide"); sl.dataset.idx = cur;
      const tr = s.transition || (deck.anim && deck.anim.transition) || "fade";
      if (tr !== "none") sl.classList.add("tr-in", "tr-" + tr);
      maxStep = 0; sl.querySelectorAll(".tq-a").forEach(el => maxStep = Math.max(maxStep, +el.dataset.st || 0));
      if (mode === "all" || back) {
        step = maxStep; sl.querySelectorAll(".tq-a").forEach((el, k) => { el.style.animationDelay = (back ? 0 : (+el.dataset.st || 0) * 0.12) + "s"; });
      } else step = 0;
      bindGames(stage, deck);
      fit(); reveal();
      root.querySelector(".cnt").textContent = (cur + 1) + " / " + deck.slides.length;
      root.querySelector(".tqp-notes").textContent = s.notes || "—";
      ctx.clearRect(0, 0, cv.width, cv.height);
      opt.onSlide && opt.onSlide(cur, s);
      if (auto) schedule();
      if (opt.speak) speak(s);
    };
    const next = () => { if (step < maxStep) { step++; reveal(); if (auto) schedule(); } else if (cur < deck.slides.length - 1) show(cur + 1); else if (auto) { stopAuto(); opt.onEnd && opt.onEnd(); } };
    const prev = () => { if (step > 0 && mode === "click") { step = 0; show(cur, true); step = maxStep; } else if (cur > 0) show(cur - 1, true); };
    const dwell = () => {
      const s = deck.slides[cur], per = opt.secPerStep || 4;
      if (s.type === "game") return (opt.gameSec || 12) * 1000;
      if (step === maxStep) {
        const words = (s.notes || "").split(/\s+/).length;
        return Math.max(per, opt.useNotesTime ? words / 2.3 / Math.max(1, maxStep + 1) : per) * 1000;
      }
      return Math.max(1.5, opt.useNotesTime ? ((s.notes || "").split(/\s+/).length / 2.3) / Math.max(1, maxStep + 1) : per) * 1000;
    };
    const schedule = () => { clearTimeout(autoH); autoH = setTimeout(next, dwell()); };
    const stopAuto = () => { auto = false; clearTimeout(autoH); root.querySelector('[data-a="auto"]').classList.remove("on"); };
    const speak = s => {
      try { if (!("speechSynthesis" in window)) return; speechSynthesis.cancel(); if (!s.notes) return; const u = new SpeechSynthesisUtterance(s.notes); const vs = speechSynthesis.getVoices(); const v = vs.find(v => /^uz/i.test(v.lang)) || vs.find(v => /^tr/i.test(v.lang)) || vs.find(v => /^ru/i.test(v.lang)); if (v) { u.voice = v; u.lang = v.lang; } u.rate = 0.95; speechSynthesis.speak(u); } catch (e) { /* ovoz yo‘q */ }
    };
    const close = () => {
      if (closed) return; closed = true; clearTimeout(autoH); clearInterval(clk); removeEventListener("resize", fit);
      try { speechSynthesis.cancel(); } catch (e) { /* */ }
      if (document.fullscreenElement) document.exitFullscreen().catch(() => { });
      root.remove(); opt.onClose && opt.onClose();
    };
    const tog = c => root.classList.toggle(c);
    const act = a => {
      ({
        prev, next, close, notes: () => tog("notes"), laser: () => { tog("laser"); root.classList.remove("draw"); }, draw: () => { tog("draw"); root.classList.remove("laser"); },
        clear: () => ctx.clearRect(0, 0, cv.width, cv.height), black: () => tog("black"), grid: () => { buildGrid(); tog("grid"); },
        auto: () => { auto = !auto; root.querySelector('[data-a="auto"]').classList.toggle("on", auto); if (auto) schedule(); else clearTimeout(autoH); },
        fs: () => { if (document.fullscreenElement) document.exitFullscreen(); else root.requestFullscreen && root.requestFullscreen().catch(() => { }); },
      })[a]();
    };
    const buildGrid = () => {
      const g = root.querySelector(".tqp-grid"); g.innerHTML = "";
      deck.slides.forEach((s, i) => { const w = document.createElement("div"); w.innerHTML = `<div class="th ${i === cur ? "cur" : ""}"></div>${i + 1}. ${E(s.title)}`; g.appendChild(w); renderInto(w.firstChild, deck, i, { width: 230 }); w.onclick = () => { root.classList.remove("grid"); show(i); }; });
    };
    root.querySelectorAll("[data-a]").forEach(b => b.onclick = e => { e.stopPropagation(); act(b.dataset.a); });
    root.addEventListener("keydown", e => {
      if (e.target.isContentEditable || e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") return;
      const k = e.key;
      if (["ArrowRight", "PageDown", " ", "Enter"].includes(k)) { e.preventDefault(); next(); }
      else if (["ArrowLeft", "PageUp", "Backspace"].includes(k)) { e.preventDefault(); prev(); }
      else if (k === "Home") show(0); else if (k === "End") show(deck.slides.length - 1);
      else if (k === "Escape") { if (root.classList.contains("grid")) tog("grid"); else if (!document.fullscreenElement) close(); }
      else { const m = { n: "notes", l: "laser", d: "draw", c: "clear", b: "black", g: "grid", a: "auto", f: "fs" }[k.toLowerCase()]; if (m) act(m); }
    });
    stage.addEventListener("click", e => { if (e.target.closest("[data-game], button, input, [contenteditable], .tg-it")) return; if (!root.classList.contains("draw")) next(); });
    let uiH = null;
    root.addEventListener("mousemove", e => {
      const l = root.querySelector(".tqp-laser"); l.style.left = e.clientX + "px"; l.style.top = e.clientY + "px";
      root.classList.add("ui"); clearTimeout(uiH); uiH = setTimeout(() => root.classList.remove("ui"), 2500);
    });
    let drawing = false;
    cv.addEventListener("pointerdown", e => { drawing = true; ctx.beginPath(); ctx.moveTo(e.clientX, e.clientY); ctx.strokeStyle = (deck._design && deck._design.accent) || "#ef4444"; ctx.lineWidth = 5; ctx.lineCap = "round"; });
    cv.addEventListener("pointermove", e => { if (drawing) { ctx.lineTo(e.clientX, e.clientY); ctx.stroke(); } });
    addEventListener("pointerup", () => drawing = false);
    let tx0 = null; root.addEventListener("touchstart", e => tx0 = e.touches[0].clientX, { passive: true });
    root.addEventListener("touchend", e => { if (tx0 == null) return; const dx = e.changedTouches[0].clientX - tx0; if (Math.abs(dx) > 60) dx < 0 ? next() : prev(); tx0 = null; });
    const clk = setInterval(() => { const s = Math.floor((Date.now() - t0) / 1000); root.querySelector("[data-tm]").textContent = String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0"); }, 1000);
    addEventListener("resize", fit);
    if (opt.captions) root.classList.add("caps");
    if (opt.rec) root.classList.add("rec");
    if (auto) root.querySelector('[data-a="auto"]').classList.add("on");
    if (opt.fullscreen && root.requestFullscreen) root.requestFullscreen().catch(() => { });
    show(cur); root.focus();
    setTimeout(() => root.classList.remove("ui"), 3000);
    return { el: root, next, prev, go: show, close, setRec: v => root.classList.toggle("rec", v) };
  }

  // Slaydni rasmga aylantirish (PowerPoint’ga aynan dizayn bilan): SVG foreignObject → canvas
  function toImage(deck, i, opt) {
    opt = opt || {};
    const [W, H] = SIZE[deck.aspect] || SIZE["16:9"], k = opt.scale || 1.5;
    const html = slideHtml(deck, deck.slides[i], i, { allOn: true }).replace(/<br>/g, "<br/>").replace(/<img([^>]*[^/])>/g, "<img$1/>").replace(/<input([^>]*[^/])>/g, "<input$1/>").replace(/<hr>/g, "<hr/>");
    const css = CSS + ".tq-a{opacity:1!important;transform:none!important;animation:none!important}.tq-slide *{animation:none!important;transition:none!important}";
    const doc = new DOMParser().parseFromString(`<div xmlns="http://www.w3.org/1999/xhtml"><style>${css.replace(/&/g, "&amp;").replace(/</g, "&lt;")}</style>${html}</div>`, "text/html");
    const xhtml = new XMLSerializer().serializeToString(doc.body.firstElementChild);
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W * k}" height="${H * k}"><foreignObject x="0" y="0" width="${W}" height="${H}" transform="scale(${k})">${xhtml}</foreignObject></svg>`;
    return new Promise((res, rej) => {
      const img = new Image();
      img.onload = () => { try { const c = document.createElement("canvas"); c.width = W * k; c.height = H * k; const g = c.getContext("2d"); g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height); g.drawImage(img, 0, 0); res(c.toDataURL("image/jpeg", 0.9)); } catch (e) { rej(e); } };
      img.onerror = () => rej(new Error("Slaydni rasmga aylantirib bo‘lmadi"));
      img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
    });
  }

  root.TQP = { CSS, ensureCss, slideHtml, renderInto, present, bindGames, SIZE, esc: E, games: Object.keys(G), toImage, genDesign, randDesignId, GEN };
})(typeof window !== "undefined" ? window : this);
