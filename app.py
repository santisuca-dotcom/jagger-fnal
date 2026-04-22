from flask import Flask, jsonify, request, render_template_string
import json, os, threading
from datetime import datetime

app = Flask(__name__)
lock = threading.Lock()

# Railway no tiene filesystem persistente — los datos viven en memoria
_db = {'transactions': [], 'tx_id_counter': 0, 'tarjetas': {}, 'tarjetas_conf': []}

# Estado compartido entre todos los dispositivos
_state = {
    'hora_fin': '05:30',
    'premio': '',
    'winner_show': False,   # True = mostrar ganador en todas las pantallas
    'winner_ts': 0,         # timestamp del ultimo show, para que los clientes detecten cambios
}

def load_data():
    return _db

def save_data(data):
    pass  # en Railway los datos ya estan en _db, no hay nada que escribir

HTML = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ranking VIP</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Oswald:wght@400;500;600;700&family=Rajdhani:wght@400;500;600&display=swap');
:root{
  --gold:#c9a227;--gold-light:#e8c84a;--gold-dim:#7a6010;
  --black:#080808;--surface:#111;--border:#2a2a2a;
  --text:#f0ece0;--text-dim:#555;--danger:#a83030;
  --white:#fff;--green:#2ecc71;
  --surface-gold:#0d0b00;
}
*{box-sizing:border-box;margin:0;padding:0;}
body{background:var(--black);color:var(--text);font-family:'Rajdhani',sans-serif;min-height:100vh;}

/* TABS */
.tabs-bar{display:flex;background:#0a0a0a;border-bottom:1px solid #222;position:sticky;top:0;z-index:100;}
.tab-btn{flex:1;padding:13px 6px;text-align:center;cursor:pointer;font-family:'Rajdhani',sans-serif;font-size:12px;font-weight:600;letter-spacing:2px;text-transform:uppercase;color:var(--text-dim);background:none;border:none;border-bottom:2px solid transparent;transition:all .2s;}
.tab-btn:hover{color:#999;}
.tab-btn.active{color:var(--gold);border-bottom:2px solid var(--gold);}
.tab-btn .dot{display:inline-block;width:5px;height:5px;border-radius:50%;background:var(--gold);margin-left:5px;vertical-align:middle;animation:blink 2s infinite;}
@keyframes blink{0%,100%{opacity:1}50%{opacity:.2}}
body.modo-presentacion .tab-btn-caja{display:none;}
body.modo-presentacion .status-bar{display:none;}
body.modo-presentacion .config-panel{display:none;}
body.modo-presentacion .tabs-bar{display:none;}

.screen{display:none;padding:22px 26px 70px;}
.screen.active{display:block;}

/* CONFIG PANEL */
.config-panel{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:14px 18px;margin-bottom:20px;}
.config-title{color:var(--gold-dim);font-size:10px;letter-spacing:2px;text-transform:uppercase;margin-bottom:10px;}
.config-row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:8px;}
.config-row:last-child{margin-bottom:0;}
.config-label{color:var(--text-dim);font-size:12px;white-space:nowrap;}
.config-input{background:#0d0d0d;border:1px solid var(--border);border-radius:6px;color:var(--text);padding:8px 12px;font-family:'Rajdhani',sans-serif;font-size:14px;}
.config-input:focus{outline:none;border-color:var(--gold);}
.config-input.wide{flex:1;min-width:180px;}
.config-input.narrow{width:110px;}
.btn-pres{background:var(--gold);color:#000;border:none;border-radius:6px;padding:9px 20px;font-family:'Rajdhani',sans-serif;font-size:13px;font-weight:700;letter-spacing:1px;cursor:pointer;white-space:nowrap;transition:background .15s;}
.btn-pres:hover{background:var(--gold-light);}
.btn-reset{background:transparent;color:#555;border:1px solid #222;border-radius:6px;padding:9px 16px;font-family:'Rajdhani',sans-serif;font-size:13px;cursor:pointer;white-space:nowrap;transition:all .15s;}
.btn-reset:hover{border-color:var(--danger);color:#cc4444;}

/* PANTALLA HEADER */
.pres-header-wrap{position:relative;margin-bottom:28px;}
.pres-clock{position:absolute;top:0;left:0;text-align:left;}
.pres-clock-hora{font-family:'Oswald',sans-serif;font-size:13px;color:var(--text-dim);letter-spacing:1px;text-transform:uppercase;}
.pres-clock-time{font-family:'Oswald',sans-serif;font-size:32px;color:#ffffff;font-weight:700;line-height:1.1;}
.pres-clock-fin{font-size:11px;color:var(--gold-dim);letter-spacing:1px;margin-top:6px;text-transform:uppercase;}
.pres-clock-fin-val{font-family:'Oswald',sans-serif;font-size:26px;color:var(--gold);font-weight:700;line-height:1.1;display:block;}
.pres-header{text-align:center;padding-top:8px;}
.pres-logo{font-family:'Oswald',sans-serif;font-size:52px;font-weight:700;color:var(--white);letter-spacing:10px;text-transform:uppercase;display:block;width:100%;}
.pres-logo .vip{color:var(--gold);}
.pres-logo .club{font-size:16px;font-weight:400;color:#5a5a5a;letter-spacing:8px;display:block;margin-top:4px;text-transform:uppercase;width:100%;}
.pres-line{height:1px;background:linear-gradient(to right,transparent,var(--gold),transparent);margin:12px auto;max-width:100%;}
.live-badge{display:inline-flex;align-items:center;gap:6px;border:1px solid #2a2a2a;border-radius:20px;padding:4px 14px;font-size:11px;color:#777;letter-spacing:1px;margin-top:6px;}
.live-dot{width:6px;height:6px;border-radius:50%;background:#3a9a5a;animation:blink 1.5s infinite;}

/* RANKING */
.ranking-wrap{max-width:100%;margin:0;padding:0 10px;}
.rank-header{display:grid;grid-template-columns:100px 1fr 130px 180px;background:#0d0d0d;border:1px solid #2a2a2a;border-radius:8px 8px 0 0;padding:12px 30px;margin-bottom:3px;}
.rank-header span{font-family:'Oswald',sans-serif;font-size:13px;font-weight:500;letter-spacing:2px;text-transform:uppercase;color:var(--gold-dim);}
.rank-header .col-r{text-align:right;}
.rank-rows{display:flex;flex-direction:column;gap:4px;}
.rank-row{display:grid;grid-template-columns:100px 1fr 130px 180px;align-items:center;background:var(--surface);border:1px solid #1e1e1e;border-radius:6px;padding:20px 30px;transition:border-color .3s;}
.rank-row.rank-1{background:var(--surface-gold);border-color:var(--gold-dim);}
.rank-row.nueva{animation:entradaFila .6s cubic-bezier(.22,1,.36,1) both;}
@keyframes entradaFila{from{opacity:0;transform:translateX(-28px)}to{opacity:1;transform:none}}
.rank-row.flash{animation:flashIn .5s ease;}
@keyframes flashIn{0%{background:#1a1500}100%{background:inherit}}
.rank-row.rank-1.flash{animation:flashIn1 .5s ease;}
@keyframes flashIn1{0%{background:#2a2000}100%{background:var(--surface-gold)}}
.rank-row.subio{animation:subioAnim .8s cubic-bezier(.22,1,.36,1) both;}
@keyframes subioAnim{
  0%  {opacity:.3;transform:translateY(22px);border-color:transparent;box-shadow:none;}
  40% {border-color:#c9a227;box-shadow:0 0 18px rgba(201,162,39,.25);background:#1a1400;}
  100%{opacity:1;transform:none;border-color:inherit;box-shadow:none;background:inherit;}
}
.rank-row.rank-1.subio{animation:subioAnim1 .8s cubic-bezier(.22,1,.36,1) both;}
@keyframes subioAnim1{
  0%  {opacity:.3;transform:translateY(22px);box-shadow:none;}
  40% {box-shadow:0 0 28px rgba(201,162,39,.4);background:#2a1f00;}
  100%{opacity:1;transform:none;box-shadow:none;background:var(--surface-gold);}
}
.rank-row.bajo{animation:bajoAnim .5s ease both;}
@keyframes bajoAnim{
  0%  {opacity:.8;transform:translateY(-10px);}
  100%{opacity:1;transform:none;}
}
.col-puesto{font-family:'Oswald',sans-serif;font-size:28px;font-weight:700;color:#444;}
.rank-row.rank-1 .col-puesto{color:var(--gold);font-size:34px;}
.rank-row.rank-2 .col-puesto{color:#aaa;}
.rank-row.rank-3 .col-puesto{color:#8a6a40;}
.col-nombre{font-family:'Oswald',sans-serif;font-size:30px;font-weight:600;color:var(--white);}
.rank-row.rank-1 .col-nombre{font-size:36px;}
.col-mesa{font-family:'Oswald',sans-serif;font-size:24px;font-weight:700;color:#e8e8e8;letter-spacing:1px;}
.rank-row.rank-1 .col-mesa{font-size:28px;color:#ffffff;}
.col-total{font-family:'Oswald',sans-serif;font-size:30px;font-weight:700;color:var(--gold);text-align:right;}
.rank-row.rank-1 .col-total{font-size:38px;}

.btn-exit-float{display:none;position:fixed;top:12px;left:16px;z-index:9999;background:transparent;color:#1c1c1c;border:none;font-size:22px;font-family:'Oswald',sans-serif;font-weight:300;cursor:pointer;padding:4px 8px;transition:color .3s;line-height:1;}
.btn-exit-float:hover{color:#555;}
body.modo-presentacion .btn-exit-float{display:block;}
.empty-msg{text-align:center;color:#222;font-size:15px;padding:70px 20px;letter-spacing:2px;font-family:'Oswald',sans-serif;}

/* PREMIO */
.premio-wrap{text-align:center;margin-top:36px;padding-bottom:20px;}
.premio-box{display:inline-block;background:var(--gold);color:#000;font-family:'Rajdhani',sans-serif;font-size:22px;font-weight:700;letter-spacing:.5px;padding:14px 44px;border-radius:6px;border:none;}
.premio-box:empty{display:none;}

/* CAJAS */
.caja-header-row{display:flex;align-items:center;gap:12px;margin-bottom:20px;}
.caja-badge{background:var(--gold);color:#000;border-radius:6px;padding:5px 14px;font-family:'Oswald',sans-serif;font-size:13px;letter-spacing:2px;font-weight:600;}
.caja-title{font-family:'Oswald',sans-serif;font-size:20px;color:var(--white);letter-spacing:1px;}
.modo-tabs{display:flex;gap:8px;margin-bottom:16px;}
.modo-tab{flex:1;padding:10px;text-align:center;background:var(--surface);border:1px solid var(--border);border-radius:8px;cursor:pointer;font-family:'Rajdhani',sans-serif;font-size:13px;font-weight:600;letter-spacing:1px;color:var(--text-dim);transition:all .2s;}
.modo-tab.active{background:#0f0e05;border-color:var(--gold-dim);color:var(--gold);}
.modo-content{display:none;}
.modo-content.active{display:block;}
.scan-hint{display:flex;align-items:center;gap:10px;background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:14px 18px;margin-bottom:16px;color:var(--text-dim);font-size:13px;letter-spacing:1px;}
.scan-hint.esperando{border-color:var(--gold-dim);color:var(--gold);}
.scan-icon{font-size:20px;opacity:.4;}
.scan-hint.esperando .scan-icon{opacity:1;animation:blink .6s infinite;}
.tarjeta-card{background:#0a1200;border:1px solid #1a3a00;border-radius:10px;padding:16px 20px;margin-bottom:16px;display:none;}
.tarjeta-card.visible{display:block;}
.tarjeta-card.sin-saldo{background:#120000;border-color:#3a0000;}
.tarjeta-top{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;}
.tarjeta-mesa-label{color:#3a6a00;font-size:11px;letter-spacing:2px;text-transform:uppercase;}
.tarjeta-card.sin-saldo .tarjeta-mesa-label{color:#6a2000;}
.tarjeta-mesa-num{font-family:'Oswald',sans-serif;font-size:32px;color:#ffffff;font-weight:700;}
.tarjeta-card.sin-saldo .tarjeta-mesa-num{color:#ff8888;}
.tarjeta-saldo-wrap{text-align:right;}
.tarjeta-saldo-label{color:#3a6a00;font-size:10px;letter-spacing:1px;text-transform:uppercase;}
.tarjeta-saldo{font-family:'Oswald',sans-serif;font-size:26px;color:var(--green);font-weight:700;}
.tarjeta-card.sin-saldo .tarjeta-saldo{color:var(--danger);}
.tarjeta-bar-wrap{height:4px;background:#1a1a1a;border-radius:2px;}
.tarjeta-bar{height:4px;background:var(--green);border-radius:2px;transition:width .5s ease;}
.tarjeta-card.sin-saldo .tarjeta-bar{background:var(--danger);}
.tarjeta-nombre{margin-top:10px;font-size:13px;color:#3a5a00;}
.tarjeta-nombre span{color:#aaddaa;font-weight:600;}
.form-card{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:20px;margin-bottom:18px;}
.field-label{color:var(--text-dim);font-size:10px;letter-spacing:2px;text-transform:uppercase;margin-bottom:6px;display:block;}
.field-input{width:100%;background:#0d0d0d;border:1px solid var(--border);border-radius:7px;color:var(--text);padding:11px 13px;font-family:'Rajdhani',sans-serif;font-size:15px;font-weight:500;transition:border-color .2s;margin-bottom:14px;}
.field-input:focus{outline:none;border-color:var(--gold);}
.field-input::placeholder{color:#333;}
.hint-miles{color:#3a3a00;font-size:11px;margin-top:-10px;margin-bottom:10px;}
.hint-miles.ok{color:#3a6a00;}
.btn-row{display:flex;gap:10px;}
.btn-add{background:var(--gold);color:#000;border:none;border-radius:7px;padding:12px 22px;font-family:'Rajdhani',sans-serif;font-size:15px;font-weight:700;letter-spacing:1px;text-transform:uppercase;cursor:pointer;flex:1;transition:background .15s,transform .1s;}
.btn-add:hover{background:var(--gold-light);}
.btn-add:active{transform:scale(.97);}
.btn-add:disabled{background:#2a2a2a;color:#555;cursor:not-allowed;}
.section-label{color:#2a2a2a;font-size:10px;letter-spacing:2px;text-transform:uppercase;margin-bottom:10px;}
.tx-list{display:flex;flex-direction:column;gap:6px;max-height:240px;overflow-y:auto;}
.tx-list::-webkit-scrollbar{width:3px;}
.tx-list::-webkit-scrollbar-thumb{background:#2a2a2a;border-radius:3px;}
.tx-item{display:flex;justify-content:space-between;align-items:center;background:var(--surface);border:1px solid #1a1a1a;border-radius:7px;padding:10px 14px;}
.tx-info{flex:1;}
.tx-name{font-size:14px;font-weight:500;color:var(--text);}
.tx-meta{font-size:11px;color:#3a3a3a;margin-top:1px;}
.tx-right{display:flex;align-items:center;gap:10px;}
.tx-amount{font-family:'Oswald',sans-serif;font-size:16px;color:var(--gold);}
.btn-del{background:none;border:1px solid #2a1a1a;color:#4a2a2a;border-radius:5px;padding:4px 8px;font-size:12px;cursor:pointer;transition:all .15s;}
.btn-del:hover{border-color:var(--danger);color:#cc4444;}
.caja-total-bar{background:var(--surface);border:1px solid #1e1a00;border-radius:8px;padding:13px 18px;display:flex;justify-content:space-between;align-items:center;margin-top:14px;}
.caja-total-label{color:#444;font-size:11px;letter-spacing:2px;text-transform:uppercase;}
.caja-total-val{font-family:'Oswald',sans-serif;font-size:24px;color:var(--gold);}
.no-tx{color:#1e1e1e;font-size:13px;padding:14px 0;letter-spacing:1px;}

/* CONFIGURACION TARJETAS */
.conf-header{margin-bottom:24px;}
.conf-title{font-family:'Oswald',sans-serif;font-size:22px;color:var(--white);letter-spacing:1px;margin-bottom:6px;}
.conf-sub{color:var(--text-dim);font-size:13px;line-height:1.7;}
.tarjetas-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:10px;margin-bottom:24px;}
.tarjeta-conf{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:14px 16px;}
.tarjeta-conf.configurada{border-color:#2a3a00;background:#0a0f00;}
.tc-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;}
.tc-num{font-family:'Oswald',sans-serif;font-size:16px;color:var(--gold-dim);font-weight:600;}
.tarjeta-conf.configurada .tc-num{color:var(--gold);}
.tc-status{font-size:10px;letter-spacing:1px;color:#2a2a2a;text-transform:uppercase;}
.tarjeta-conf.configurada .tc-status{color:#3a6a00;}
.tc-btns{display:flex;gap:6px;align-items:center;}
.tc-scan-btn{background:#1a1a1a;color:#555;border:1px solid #2a2a2a;border-radius:5px;padding:4px 10px;font-size:11px;cursor:pointer;font-family:'Rajdhani',sans-serif;font-weight:600;letter-spacing:1px;transition:all .15s;}
.tc-scan-btn:hover{border-color:var(--gold-dim);color:var(--gold);}
.tc-scan-btn.activo{border-color:var(--gold);color:var(--gold);animation:blink .6s infinite;}
.tc-confirm-btn{background:var(--gold);color:#000;border:none;border-radius:5px;padding:4px 10px;font-size:11px;cursor:pointer;font-family:'Rajdhani',sans-serif;font-weight:700;letter-spacing:1px;transition:background .15s;}
.tc-confirm-btn:hover{background:var(--gold-light);}
.tc-clear-btn{background:none;color:#333;border:1px solid #1e1e1e;border-radius:5px;padding:4px 8px;font-size:11px;cursor:pointer;transition:all .15s;}
.tc-clear-btn:hover{border-color:var(--danger);color:#cc4444;}
.tc-field{display:flex;flex-direction:column;gap:4px;margin-bottom:8px;}
.tc-label{font-size:9px;letter-spacing:1px;color:var(--text-dim);text-transform:uppercase;}
.tc-input{background:#0d0d0d;border:1px solid var(--border);border-radius:5px;color:var(--text);padding:7px 10px;font-family:'Rajdhani',sans-serif;font-size:14px;font-weight:500;width:100%;}
.tc-input:focus{outline:none;border-color:var(--gold);}
.tc-input::placeholder{color:#333;}
.tc-code{font-size:10px;color:#2a2a2a;margin-top:4px;font-family:monospace;}
.tarjeta-conf.configurada .tc-code{color:#2a4a00;}
.tc-saldo-bar{margin-top:8px;}
.tc-saldo-info{display:flex;justify-content:space-between;font-size:11px;margin-bottom:4px;}
.tc-saldo-used{color:var(--danger);}
.tc-saldo-left{color:var(--green);}
.tc-bar-wrap{height:3px;background:#1a1a1a;border-radius:2px;}
.tc-bar-fill{height:3px;background:var(--green);border-radius:2px;transition:width .5s;}
.conf-actions{display:flex;gap:10px;flex-wrap:wrap;}
.btn-guardar-conf{background:var(--gold);color:#000;border:none;border-radius:7px;padding:12px 30px;font-family:'Rajdhani',sans-serif;font-size:15px;font-weight:700;letter-spacing:1px;cursor:pointer;transition:background .15s;}
.btn-guardar-conf:hover{background:var(--gold-light);}
.btn-limpiar-conf{background:transparent;color:#555;border:1px solid #222;border-radius:7px;padding:12px 20px;font-family:'Rajdhani',sans-serif;font-size:14px;cursor:pointer;transition:all .15s;}
.btn-limpiar-conf:hover{border-color:var(--danger);color:#cc4444;}

/* STATUS BAR */
.status-bar{position:fixed;bottom:0;left:0;right:0;background:#050505;border-top:1px solid #141414;padding:6px 18px;display:flex;justify-content:space-between;align-items:center;font-size:11px;color:#2a2a2a;letter-spacing:1px;z-index:200;}
.status-ok{color:#3a6a3a;}
.status-err{color:var(--danger);}
.toast{position:fixed;bottom:40px;left:50%;transform:translateX(-50%);background:#1a2a00;border:1px solid #3a6a00;color:var(--green);padding:10px 24px;border-radius:8px;font-size:14px;font-weight:600;z-index:9999;opacity:0;transition:opacity .3s;pointer-events:none;white-space:nowrap;}
.toast.show{opacity:1;}
.toast.error{background:#2a0000;border-color:#6a0000;color:#ff6666;}

/* ══════════════════════════════════════════
   PANEL DE PERSONALIZACION
══════════════════════════════════════════ */
.custom-section{margin-bottom:28px;}
.custom-section-title{font-family:'Oswald',sans-serif;font-size:16px;color:var(--gold);letter-spacing:2px;text-transform:uppercase;margin-bottom:14px;padding-bottom:6px;border-bottom:1px solid #1e1e1e;}
.color-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px;margin-bottom:10px;}
.color-item{display:flex;align-items:center;gap:10px;background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:10px 14px;}
.color-swatch{width:36px;height:36px;border-radius:6px;border:2px solid #333;cursor:pointer;flex-shrink:0;position:relative;overflow:hidden;}
.color-swatch input[type=color]{position:absolute;inset:-4px;width:calc(100%+8px);height:calc(100%+8px);border:none;cursor:pointer;opacity:0;}
.color-label{font-size:12px;color:var(--text-dim);letter-spacing:1px;flex:1;}
.color-hex{font-size:11px;color:#444;font-family:monospace;}
.custom-text-row{display:flex;gap:12px;align-items:center;background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:12px 16px;margin-bottom:10px;}
.custom-text-label{font-size:12px;color:var(--text-dim);letter-spacing:1px;white-space:nowrap;min-width:130px;}
.custom-text-input{flex:1;background:#0d0d0d;border:1px solid var(--border);border-radius:6px;color:var(--text);padding:9px 12px;font-family:'Rajdhani',sans-serif;font-size:14px;}
.custom-text-input:focus{outline:none;border-color:var(--gold);}
.btn-custom-save{background:var(--gold);color:#000;border:none;border-radius:7px;padding:12px 32px;font-family:'Rajdhani',sans-serif;font-size:15px;font-weight:700;letter-spacing:1px;cursor:pointer;transition:background .15s;margin-right:10px;}
.btn-custom-save:hover{background:var(--gold-light);}
.btn-custom-reset{background:transparent;color:#555;border:1px solid #222;border-radius:7px;padding:12px 20px;font-family:'Rajdhani',sans-serif;font-size:14px;cursor:pointer;transition:all .15s;}
.btn-custom-reset:hover{border-color:var(--danger);color:#cc4444;}
.preview-bar{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:16px 20px;margin-bottom:20px;text-align:center;}
.preview-label{font-size:10px;color:var(--text-dim);letter-spacing:2px;text-transform:uppercase;margin-bottom:8px;}
.preview-logo{font-family:'Oswald',sans-serif;font-size:32px;font-weight:700;letter-spacing:6px;color:var(--white);}
.preview-logo .vip-prev{color:var(--gold);}
.preview-logo .club-prev{font-size:13px;font-weight:400;color:#5a5a5a;letter-spacing:5px;display:block;margin-top:2px;}

/* ══════════════════════════════════════════
   ANIMACION GANADOR
══════════════════════════════════════════ */
#winner-overlay{
  display:none;
  position:fixed;inset:0;z-index:10000;
  background:rgba(0,0,0,0.97);
  flex-direction:column;align-items:center;justify-content:center;
  overflow:hidden;
}
#winner-overlay.show{display:flex;}

/* Confetti particles */
.confetti-wrap{position:absolute;inset:0;pointer-events:none;overflow:hidden;}
.confetti-piece{
  position:absolute;top:-20px;
  width:10px;height:16px;
  border-radius:2px;
  animation:confettiFall linear infinite;
}
@keyframes confettiFall{
  0%  {transform:translateY(-20px) rotate(0deg);opacity:1;}
  100%{transform:translateY(110vh) rotate(720deg);opacity:.2;}
}

/* Destellos radiales */
.winner-rays{
  position:absolute;inset:0;
  background:conic-gradient(from 0deg, transparent 0deg, rgba(201,162,39,0.04) 10deg, transparent 20deg,
    transparent 40deg, rgba(201,162,39,0.04) 50deg, transparent 60deg,
    transparent 80deg, rgba(201,162,39,0.04) 90deg, transparent 100deg,
    transparent 120deg, rgba(201,162,39,0.04) 130deg, transparent 140deg,
    transparent 160deg, rgba(201,162,39,0.04) 170deg, transparent 180deg,
    transparent 200deg, rgba(201,162,39,0.04) 210deg, transparent 220deg,
    transparent 240deg, rgba(201,162,39,0.04) 250deg, transparent 260deg,
    transparent 280deg, rgba(201,162,39,0.04) 290deg, transparent 300deg,
    transparent 320deg, rgba(201,162,39,0.04) 330deg, transparent 340deg,
    transparent 360deg);
  animation:raysRotate 12s linear infinite;
  pointer-events:none;
}
@keyframes raysRotate{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}

.winner-content{
  position:relative;z-index:2;
  text-align:center;
  animation:winnerEntrada 1s cubic-bezier(.22,1,.36,1) both;
}
@keyframes winnerEntrada{
  0%  {opacity:0;transform:scale(.5) translateY(60px);}
  60% {transform:scale(1.05) translateY(-10px);}
  100%{opacity:1;transform:scale(1) translateY(0);}
}

.winner-corona{font-size:80px;animation:coronaPulse 1.5s ease-in-out infinite alternate;display:block;margin-bottom:10px;}
@keyframes coronaPulse{from{transform:scale(1) rotate(-5deg)}to{transform:scale(1.15) rotate(5deg)}}

.winner-titulo{
  font-family:'Oswald',sans-serif;
  font-size:22px;font-weight:500;
  letter-spacing:10px;text-transform:uppercase;
  color:var(--gold-dim);margin-bottom:6px;
}
.winner-nombre{
  font-family:'Oswald',sans-serif;
  font-size:clamp(52px,8vw,110px);
  font-weight:700;
  color:#fff;
  letter-spacing:4px;
  text-transform:uppercase;
  line-height:1;
  margin-bottom:10px;
  text-shadow:0 0 60px rgba(201,162,39,.5);
  animation:nombreGlow 2s ease-in-out infinite alternate;
}
@keyframes nombreGlow{
  from{text-shadow:0 0 40px rgba(201,162,39,.3);}
  to  {text-shadow:0 0 80px rgba(201,162,39,.8), 0 0 120px rgba(201,162,39,.3);}
}
.winner-line{
  height:2px;
  background:linear-gradient(to right,transparent,var(--gold),transparent);
  margin:16px auto;width:80%;
  animation:lineExpand 1s ease both;animation-delay:.5s;
  transform-origin:center;
}
@keyframes lineExpand{from{transform:scaleX(0)}to{transform:scaleX(1)}}

.winner-info-row{
  display:flex;gap:60px;justify-content:center;align-items:center;
  margin:20px 0;flex-wrap:wrap;
}
.winner-info-block{text-align:center;}
.winner-info-label{
  font-size:12px;letter-spacing:3px;text-transform:uppercase;
  color:var(--gold-dim);margin-bottom:4px;
}
.winner-info-val{
  font-family:'Oswald',sans-serif;
  font-size:clamp(28px,4vw,52px);
  font-weight:700;color:var(--gold);
}

.winner-mensaje{
  font-family:'Rajdhani',sans-serif;
  font-size:clamp(20px,3vw,36px);
  font-weight:600;
  color:#fff;
  margin-top:24px;
  padding:16px 40px;
  border:2px solid var(--gold);
  border-radius:8px;
  background:rgba(201,162,39,0.08);
  max-width:90vw;
  line-height:1.3;
  animation:mensajeAppear 1s ease both;animation-delay:.8s;
  opacity:0;
}
@keyframes mensajeAppear{from{opacity:0;transform:translateY(20px)}to{opacity:1;transform:none}}

.winner-close{
  position:fixed;top:20px;right:28px;z-index:10001;
  background:transparent;color:#333;border:none;
  font-size:28px;cursor:pointer;font-family:'Oswald',sans-serif;
  transition:color .2s;line-height:1;
}
.winner-close:hover{color:#888;}

/* Boton manual ganador */
.btn-show-winner{
  background:linear-gradient(135deg,#c9a227,#e8c84a);
  color:#000;border:none;border-radius:7px;
  padding:10px 24px;
  font-family:'Rajdhani',sans-serif;font-size:14px;font-weight:700;
  letter-spacing:1px;cursor:pointer;
  transition:all .2s;
  box-shadow:0 4px 20px rgba(201,162,39,.3);
}
.btn-show-winner:hover{transform:translateY(-1px);box-shadow:0 6px 28px rgba(201,162,39,.4);}
</style>
</head>
<body>

<div class="tabs-bar">
  <button class="tab-btn active" onclick="showTab('pantalla')" id="tbtn-pantalla">Pantalla <span class="dot"></span></button>
  <button class="tab-btn tab-btn-caja" onclick="showTab('caja1')" id="tbtn-caja1">Caja 1</button>
  <button class="tab-btn tab-btn-caja" onclick="showTab('caja2')" id="tbtn-caja2">Caja 2</button>
  <button class="tab-btn tab-btn-caja" onclick="showTab('caja3')" id="tbtn-caja3">Caja 3</button>
  <button class="tab-btn tab-btn-caja" onclick="showTab('config')" id="tbtn-config">Tarjetas</button>
  <button class="tab-btn tab-btn-caja" onclick="showTab('custom')" id="tbtn-custom">Diseño</button>
</div>

<!-- PANTALLA -->
<div id="tab-pantalla" class="screen active">
  <div class="config-panel">
    <div class="config-title">Configuracion de pantalla</div>
    <div class="config-row">
      <span class="config-label">Premio:</span>
      <input class="config-input wide" id="msg-input" type="text" placeholder="Ej: El ganador se lleva una botella gratis" oninput="updateMsg()" />
      <button class="btn-pres" onclick="activarPresentacion()">Modo Presentacion</button>
      <button class="btn-reset" onclick="resetNoche()">Resetear noche</button>
    </div>
    <div class="config-row">
      <span class="config-label">Hora de finalizacion:</span>
      <input class="config-input narrow" id="hora-fin-input" type="time" value="05:30" oninput="updateHoraFin()" />
      <button class="btn-show-winner" onclick="mostrarGanadorManual()">🏆 Mostrar Ganador Ahora</button>
    </div>
  </div>

  <div class="pres-header-wrap">
    <div class="pres-clock">
      <div class="pres-clock-hora">Hora</div>
      <div class="pres-clock-time" id="clock-display">00:00</div>
      <div class="pres-clock-fin">Finaliza</div>
      <span class="pres-clock-fin-val" id="clock-fin">05:30</span>
    </div>
    <div class="pres-header">
      <div class="pres-logo" id="main-logo">RANKING <span class="vip" id="logo-vip">VIP</span><span class="club" id="logo-club">JAGGER CLUB</span></div>
      <div class="pres-line"></div>
      <div class="live-badge"><span class="live-dot"></span> EN VIVO</div>
    </div>
  </div>

  <div class="ranking-wrap">
    <div class="rank-header" id="rank-header" style="display:none">
      <span>PUESTO</span><span>NOMBRE</span><span>MESA</span><span class="col-r">TOTAL</span>
    </div>
    <div class="rank-rows" id="rank-rows"></div>
    <div id="empty-msg" class="empty-msg">Aun no hay consumos registrados</div>
  </div>
  <div class="premio-wrap"><div class="premio-box" id="premio-box"></div></div>
  <div id="credit-pres" style="text-align:center;margin-top:18px;color:#2a2a2a;font-family:'Rajdhani',sans-serif;font-size:13px;letter-spacing:2px;">Made by Santino Sucatti</div>
</div>

<button class="btn-exit-float" onclick="salirPresentacion()">&lt;</button>

<!-- CAJAS -->
<div id="tab-caja1" class="screen"><div id="caja-inner-1"></div></div>
<div id="tab-caja2" class="screen"><div id="caja-inner-2"></div></div>
<div id="tab-caja3" class="screen"><div id="caja-inner-3"></div></div>

<!-- CONFIGURACION TARJETAS -->
<div id="tab-config" class="screen">
  <div class="conf-header">
    <div class="conf-title">Configuracion de Tarjetas</div>
    <div class="conf-sub">
      La mesa se asigna automaticamente igual al numero de tarjeta (Tarjeta 1 = Mesa 1).<br>
      Solo tenes que vincular la tarjeta fisica y poner el saldo inicial en miles (50 = $50.000).<br>
      Presiona LEER en el slot y pasa la tarjeta por el lector.
    </div>
  </div>
  <div class="tarjetas-grid" id="tarjetas-grid"></div>
  <div style="background:#1a0e00;border:2px solid #c9a227;border-radius:10px;padding:14px 20px;margin-bottom:18px;display:flex;align-items:center;gap:14px;">
    <span style="font-size:28px;">⚠️</span>
    <div>
      <div style="font-family:'Oswald',sans-serif;font-size:15px;color:#c9a227;letter-spacing:1px;font-weight:700;margin-bottom:3px;">MUY IMPORTANTE</div>
      <div style="font-size:13px;color:#e8c84a;line-height:1.6;">Después de <strong>cualquier cambio</strong> (vincular tarjeta, cambiar saldo, limpiar slot) siempre hacé click en <strong>"Guardar configuración"</strong>. Si no guardás, los cambios se pierden al recargar la página.</div>
    </div>
  </div>
  <div class="conf-actions">
    <button class="btn-guardar-conf" onclick="guardarTarjetas()">💾 Guardar configuracion</button>
    <button class="btn-limpiar-conf" onclick="limpiarTarjetas()">Limpiar todo</button>
  </div>
</div>

<!-- ══ PANEL PERSONALIZACION ══ -->
<div id="tab-custom" class="screen">
  <div class="conf-header">
    <div class="conf-title">🎨 Personalización</div>
    <div class="conf-sub">Cambia colores, textos y nombres del club. Los cambios se aplican en tiempo real.</div>
  </div>

  <!-- Preview -->
  <div class="preview-bar">
    <div class="preview-label">Vista previa del logo</div>
    <div class="preview-logo" id="prev-logo">RANKING <span class="vip-prev" id="prev-vip">VIP</span><span class="club-prev" id="prev-club">JAGGER CLUB</span></div>
  </div>

  <!-- Textos -->
  <div class="custom-section">
    <div class="custom-section-title">Textos</div>
    <div class="custom-text-row">
      <span class="custom-text-label">Texto junto al nombre (ej: VIP, GOLD, PLUS...)</span>
      <input class="custom-text-input" id="ct-vip" type="text" placeholder="VIP" value="VIP" oninput="previewTextos()" />
    </div>
    <div class="custom-text-row">
      <span class="custom-text-label">Mensaje ganador</span>
      <input class="custom-text-input" id="ct-winner-msg" type="text" placeholder="¡EL GANADOR DE LA NOCHE!" value="¡EL GANADOR DE LA NOCHE!" />
    </div>
    <div class="custom-text-row">
      <span class="custom-text-label">Subtítulo ganador</span>
      <input class="custom-text-input" id="ct-winner-sub" type="text" placeholder="Ej: ¡Se lleva la botella!" value="" />
    </div>
  </div>

  <!-- Colores -->
  <div class="custom-section">
    <div class="custom-section-title">Colores</div>
    <div class="color-grid" id="color-grid"></div>
  </div>

  <div style="display:flex;gap:10px;flex-wrap:wrap;">
    <button class="btn-custom-save" onclick="aplicarPersonalizacion()">✓ Aplicar cambios</button>
    <button class="btn-custom-reset" onclick="resetPersonalizacion()">Restaurar defaults</button>
  </div>
</div>

<!-- ══ OVERLAY GANADOR ══ -->
<div id="winner-overlay">
  <div class="winner-rays"></div>
  <div class="confetti-wrap" id="confetti-wrap"></div>
  <button class="winner-close" onclick="cerrarGanador()">✕</button>
  <div class="winner-content">
    <span class="winner-corona">👑</span>
    <div class="winner-titulo" id="winner-titulo">GANADOR DE LA NOCHE</div>
    <div class="winner-nombre" id="winner-nombre">—</div>
    <div class="winner-line"></div>
    <div class="winner-info-row">
      <div class="winner-info-block">
        <div class="winner-info-label">Mesa</div>
        <div class="winner-info-val" id="winner-mesa">—</div>
      </div>
      <div class="winner-info-block">
        <div class="winner-info-label">Total consumido</div>
        <div class="winner-info-val" id="winner-total">—</div>
      </div>
    </div>
    <div class="winner-mensaje" id="winner-mensaje"></div>
  </div>
</div>

<div class="status-bar">
  <span id="status-txt">Conectando...</span>
  <span id="last-update"></span>
</div>
<div class="toast" id="toast"></div>

<script>
let txData = [];
let tarjetasData = {};
let confTarjetas = Array.from({length:30}, (_,i) => ({slot:i+1, codigo:'', saldo_inicial:''}));
let scanSlotActivo = null;
let cajaFocus = 0;
let globalBuffer = '';
let globalTimeout = null;
let horaFin = '05:30';
let ganadorMostrado = false;

// ══════════════════════════════════════════
//  PERSONALIZACION
// ══════════════════════════════════════════
const COLOR_DEFS = [
  {key:'--gold',       label:'Dorado principal — logo VIP, números del ranking, totales, botones principales y barra del ganador', default:'#c9a227'},
  {key:'--gold-light', label:'Dorado claro — color al pasar el mouse por encima de botones dorados', default:'#e8c84a'},
  {key:'--gold-dim',   label:'Dorado oscuro — títulos de sección, línea decorativa del header, texto secundario dorado', default:'#7a6010'},
  {key:'--black',      label:'Fondo principal — color de fondo de TODA la pantalla', default:'#080808'},
  {key:'--surface',    label:'Superficies — fondo de paneles, tarjetas, filas del ranking y formularios', default:'#111111'},
  {key:'--border',     label:'Bordes — líneas que rodean los paneles, tarjetas y separadores', default:'#2a2a2a'},
  {key:'--text',       label:'Texto principal — todo el texto de contenido, etiquetas e instrucciones', default:'#f0ece0'},
  {key:'--text-dim',   label:'Texto secundario — hints, subtítulos, labels de campos y texto apagado', default:'#555555'},
  {key:'--white',      label:'Blanco — nombres de clientes en el ranking y encabezados principales', default:'#ffffff'},
  {key:'--green',      label:'Verde — saldo disponible de tarjetas e indicador de conexión activa', default:'#2ecc71'},
  {key:'--danger',     label:'Rojo — errores, saldo insuficiente, botones de eliminar y resetear', default:'#a83030'},
];

let customColors = {};
COLOR_DEFS.forEach(c => customColors[c.key] = c.default);

function buildColorGrid() {
  const grid = document.getElementById('color-grid');
  grid.innerHTML = COLOR_DEFS.map(c => {
    const val = customColors[c.key];
    const hexId = 'hex-' + c.key.replace(/--/g,'').replace(/-/g,'_');
    const inputId = 'inp-' + c.key.replace(/--/g,'').replace(/-/g,'_');
    const swatchId = 'sw-' + c.key.replace(/--/g,'').replace(/-/g,'_');
    return `<div class="color-item">
      <div class="color-swatch" id="${swatchId}" style="background:${val}">
        <input type="color" id="${inputId}" value="${val}" data-key="${c.key}" oninput="onColorChange(this)" />
      </div>
      <div style="flex:1">
        <div class="color-label">${c.label}</div>
        <div class="color-hex" id="${hexId}">${val}</div>
      </div>
      <button onclick="resetColorSingle('${c.key}')" title="Restablecer este color" style="background:none;border:1px solid #2a2a2a;color:#444;border-radius:5px;padding:4px 8px;font-size:11px;cursor:pointer;font-family:'Rajdhani',sans-serif;letter-spacing:1px;transition:all .15s;white-space:nowrap;" onmouseover="this.style.borderColor='#c9a227';this.style.color='#c9a227'" onmouseout="this.style.borderColor='#2a2a2a';this.style.color='#444'">↺ Default</button>
    </div>`;
  }).join('');
}

function resetColorSingle(key) {
  const def = COLOR_DEFS.find(c => c.key === key);
  if (!def) return;
  customColors[key] = def.default;
  document.documentElement.style.setProperty(key, def.default);
  // Update swatch bg
  const swatchId = 'sw-' + key.replace(/--/g,'').replace(/-/g,'_');
  const sw = document.getElementById(swatchId);
  if (sw) sw.style.background = def.default;
  // Update input value
  const inputId = 'inp-' + key.replace(/--/g,'').replace(/-/g,'_');
  const inp = document.getElementById(inputId);
  if (inp) inp.value = def.default;
  // Update hex label
  const hexId = 'hex-' + key.replace(/--/g,'').replace(/-/g,'_');
  const hexEl = document.getElementById(hexId);
  if (hexEl) hexEl.textContent = def.default;
  // Special: update preview gold
  if (key === '--gold') document.getElementById('prev-vip').style.color = def.default;
  if (key === '--surface') {
    const goldTint = blendSurfaceGold(def.default);
    document.documentElement.style.setProperty('--surface-gold', goldTint);
  }
  showToast('Color restablecido al default');
}

function blendSurfaceGold(surfaceHex) {
  // Mix the surface color with a subtle golden tint for rank-1
  try {
    const r = parseInt(surfaceHex.slice(1,3),16);
    const g = parseInt(surfaceHex.slice(3,5),16);
    const b = parseInt(surfaceHex.slice(5,7),16);
    // Add slight golden warmth: shift toward gold (#c9a227)
    const nr = Math.min(255, Math.round(r * 0.85 + 0xc9 * 0.15));
    const ng = Math.min(255, Math.round(g * 0.88 + 0xa2 * 0.12));
    const nb = Math.min(255, Math.round(b * 0.95 + 0x27 * 0.05));
    return '#' + nr.toString(16).padStart(2,'0') + ng.toString(16).padStart(2,'0') + nb.toString(16).padStart(2,'0');
  } catch(e) { return surfaceHex; }
}

function onColorChange(el) {
  const key = el.dataset.key;
  const val = el.value;
  customColors[key] = val;
  el.parentElement.style.background = val;
  const hexId = 'hex-' + key.replace(/--/g,'').replace(/-/g,'_');
  const hexEl = document.getElementById(hexId);
  if (hexEl) hexEl.textContent = val;
  // Aplicar en tiempo real
  document.documentElement.style.setProperty(key, val);
  // When surface changes, also update the gold-tinted surface for rank-1
  if (key === '--surface') {
    const goldTint = blendSurfaceGold(val);
    document.documentElement.style.setProperty('--surface-gold', goldTint);
  }
  // Update preview gold
  if (key === '--gold') {
    document.getElementById('prev-vip').style.color = val;
  }
}

function previewTextos() {
  const vip  = document.getElementById('ct-vip').value  || 'VIP';
  document.getElementById('prev-club').textContent = 'JAGGER CLUB';
  document.getElementById('prev-vip').textContent  = vip;
}

function aplicarPersonalizacion() {
  // Colores
  COLOR_DEFS.forEach(c => {
    document.documentElement.style.setProperty(c.key, customColors[c.key]);
  });
  // Sync surface-gold tint
  if (customColors['--surface']) {
    document.documentElement.style.setProperty('--surface-gold', blendSurfaceGold(customColors['--surface']));
  }
  // Textos logo
  const vip  = document.getElementById('ct-vip').value  || 'VIP';
  document.getElementById('logo-club').textContent = 'JAGGER CLUB';
  document.getElementById('logo-vip').textContent  = vip;
  // Guardar en localStorage para persistir
  try {
    localStorage.setItem('rankingVIP_colors', JSON.stringify(customColors));
    localStorage.setItem('rankingVIP_vip', vip);
    const wm = document.getElementById('ct-winner-msg').value;
    const ws = document.getElementById('ct-winner-sub').value;
    localStorage.setItem('rankingVIP_wmsg', wm);
    localStorage.setItem('rankingVIP_wsub', ws);
  } catch(e){}
  showToast('Personalización aplicada');
}

function resetPersonalizacion() {
  if (!confirm('Restaurar todos los colores y textos al default?')) return;
  COLOR_DEFS.forEach(c => {
    customColors[c.key] = c.default;
    document.documentElement.style.setProperty(c.key, c.default);
  });
  document.documentElement.style.setProperty('--surface-gold', '#0d0b00');
  document.getElementById('ct-vip').value  = 'VIP';
  document.getElementById('logo-club').textContent = 'JAGGER CLUB';
  document.getElementById('logo-vip').textContent  = 'VIP';
  try { localStorage.removeItem('rankingVIP_colors'); localStorage.removeItem('rankingVIP_club'); localStorage.removeItem('rankingVIP_vip'); } catch(e){}
  buildColorGrid();
  previewTextos();
  showToast('Colores restaurados');
}

function cargarPersonalizacionGuardada() {
  try {
    const savedColors = localStorage.getItem('rankingVIP_colors');
    if (savedColors) {
      customColors = JSON.parse(savedColors);
      COLOR_DEFS.forEach(c => {
        if (customColors[c.key]) document.documentElement.style.setProperty(c.key, customColors[c.key]);
      });
    }
    const club = localStorage.getItem('rankingVIP_club');
    const vip  = localStorage.getItem('rankingVIP_vip');
    if (vip)  { document.getElementById('logo-vip').textContent  = vip;  document.getElementById('ct-vip').value  = vip;  document.getElementById('prev-vip').textContent  = vip; }
    const wm = localStorage.getItem('rankingVIP_wmsg');
    const ws = localStorage.getItem('rankingVIP_wsub');
    if (wm) document.getElementById('ct-winner-msg').value = wm;
    if (ws) document.getElementById('ct-winner-sub').value = ws;
  } catch(e){}
}

// ══════════════════════════════════════════
//  ANIMACION GANADOR
// ══════════════════════════════════════════
function generarConfetti() {
  const wrap = document.getElementById('confetti-wrap');
  wrap.innerHTML = '';
  const colors = ['#c9a227','#e8c84a','#fff','#f0ece0','#2ecc71','#e74c3c','#3498db','#9b59b6','#ff9f43'];
  for (let i = 0; i < 120; i++) {
    const el = document.createElement('div');
    el.className = 'confetti-piece';
    el.style.left = Math.random() * 100 + 'vw';
    el.style.background = colors[Math.floor(Math.random() * colors.length)];
    el.style.width = (6 + Math.random() * 10) + 'px';
    el.style.height = (10 + Math.random() * 16) + 'px';
    el.style.animationDuration = (3 + Math.random() * 5) + 's';
    el.style.animationDelay = (Math.random() * 4) + 's';
    el.style.borderRadius = Math.random() > 0.5 ? '50%' : '2px';
    wrap.appendChild(el);
  }
}

function mostrarGanador() {
  const totals = {}, mesas = {};
  txData.forEach(t => {
    totals[t.name] = (totals[t.name]||0) + t.amount;
    if (t.mesa && !mesas[t.name]) mesas[t.name] = t.mesa;
  });
  const nombres = Object.keys(totals).sort((a,b) => totals[b]-totals[a]);
  if (!nombres.length) { showToast('No hay consumos registrados aun', true); return; }

  const ganador = nombres[0];
  const mesa = mesas[ganador] || '—';
  const total = totals[ganador];

  const wmsg = (document.getElementById('ct-winner-msg').value || '¡EL GANADOR DE LA NOCHE!').toUpperCase();
  const wsub = document.getElementById('ct-winner-sub').value || '';
  const premio = document.getElementById('msg-input').value.trim();

  document.getElementById('winner-titulo').textContent = wmsg;
  document.getElementById('winner-nombre').textContent = ganador.toUpperCase();
  document.getElementById('winner-mesa').textContent = mesa;
  document.getElementById('winner-total').textContent = fmt(total);

  const msgEl = document.getElementById('winner-mensaje');
  const textoFinal = wsub || premio || '';
  msgEl.textContent = textoFinal;
  msgEl.style.display = textoFinal ? 'block' : 'none';

  generarConfetti();
  document.getElementById('winner-overlay').classList.add('show');
}

function mostrarGanadorManual() {
  ganadorMostrado = true;
  mostrarGanador();
  fetch('/api/winner/show',{method:'POST'});
}

function cerrarGanador() {
  document.getElementById('winner-overlay').classList.remove('show');
  fetch('/api/winner/hide',{method:'POST'});
}

// ══════════════════════════════════════════
//  RELOJ Y DETECCION DE HORA LIMITE
// ══════════════════════════════════════════
function tickClock() {
  const now = new Date();
  const h = String(now.getHours()).padStart(2,'0');
  const m = String(now.getMinutes()).padStart(2,'0');
  const el = document.getElementById('clock-display');
  if (el) el.textContent = h + ':' + m;

  // Detectar hora fin
  if (horaFin && !ganadorMostrado && txData.length > 0) {
    const [fh, fm] = horaFin.split(':').map(Number);
    if (now.getHours() === fh && now.getMinutes() === fm && now.getSeconds() < 30) {
      ganadorMostrado = true;
      mostrarGanador();
      fetch('/api/winner/show',{method:'POST'});
    }
  }
}
setInterval(tickClock, 1000);
tickClock();



// ══════════════════════════════════════════
//  LECTOR DE TARJETA
// ══════════════════════════════════════════
let pendingCodigos = {};
let lastKeyTime = 0;
const READER_SPEED_MS = 80;

document.addEventListener('keydown', (e) => {
  ['caja1','caja2','caja3'].forEach((s,i) => {
    const tab = document.getElementById('tab-'+s);
    if (tab && tab.classList.contains('active')) cajaFocus = i+1;
  });
  const enConfig = document.getElementById('tab-config') && document.getElementById('tab-config').classList.contains('active');
  const active = document.activeElement;

  const now = Date.now();
  const timeSinceLast = now - lastKeyTime;
  const isReaderSpeed = globalBuffer.length > 0 && timeSinceLast < READER_SPEED_MS;

  if (active && active.tagName === 'INPUT' && !active.classList.contains('tc-input')) {
    if (!isReaderSpeed && e.key !== 'Enter') return;
  }

  if (e.key === 'Enter') {
    if (globalBuffer.length > 1) {
      const codigo = globalBuffer.trim();
      if (enConfig && scanSlotActivo !== null) {
        pendingCodigos[scanSlotActivo] = codigo;
        const btn = document.getElementById('scan-btn-'+scanSlotActivo);
        if (btn) { btn.textContent='LEER'; btn.classList.remove('activo'); }
        const codeEl = document.getElementById('tc-code-'+scanSlotActivo);
        if (codeEl) codeEl.textContent = 'Leida: ' + codigo;
        const confirmBtn = document.getElementById('confirm-btn-'+scanSlotActivo);
        if (confirmBtn) confirmBtn.style.display = 'inline-block';
        const slotNum = confTarjetas[scanSlotActivo] ? confTarjetas[scanSlotActivo].slot : '?';
        showToast('Tarjeta leida con exito para Mesa ' + slotNum + ' — presiona CONFIRMAR');
        scanSlotActivo = null;
      } else if (cajaFocus > 0) {
        procesarTarjetaEnCaja(codigo, cajaFocus);
      }
    }
    globalBuffer = '';
    lastKeyTime = 0;
    clearTimeout(globalTimeout);
  } else if (e.key.length === 1) {
    globalBuffer += e.key;
    lastKeyTime = now;
    clearTimeout(globalTimeout);
    globalTimeout = setTimeout(() => { globalBuffer = ''; lastKeyTime = 0; }, 500);
  }
});

function confirmarVinculo(idx) {
  const codigo = pendingCodigos[idx];
  if (!codigo) { showToast('Primero pasa la tarjeta por el lector', true); return; }
  confTarjetas[idx].codigo = codigo;
  delete pendingCodigos[idx];
  const codeEl = document.getElementById('tc-code-'+idx);
  if (codeEl) codeEl.textContent = 'Cod: ' + codigo;
  const tcEl = document.getElementById('tc-'+idx);
  if (tcEl) tcEl.classList.add('configurada');
  const confirmBtn = document.getElementById('confirm-btn-'+idx);
  if (confirmBtn) confirmBtn.style.display = 'none';
  const statusEl = document.getElementById('tc-status-'+idx);
  if (statusEl) { statusEl.textContent = 'Vinculada'; statusEl.style.color = '#3a9a5a'; }
  showToast('Tarjeta vinculada a Mesa ' + confTarjetas[idx].slot);
}

function procesarTarjetaEnCaja(codigo, caja) {
  const idx = confTarjetas.findIndex(t => t.codigo === codigo);
  if (idx === -1) { showToast('Tarjeta no configurada — vinculala primero en la pestana Tarjetas', true); return; }
  const conf = confTarjetas[idx];
  const mesa = String(conf.slot);
  const saldoInfo = tarjetasData[codigo];
  const saldoActual = (saldoInfo && saldoInfo.saldo_actual !== undefined) ? saldoInfo.saldo_actual : parseFloat(conf.saldo_inicial||0)*1000;
  const saldoInicial = parseFloat(conf.saldo_inicial||0)*1000;
  const nombre = saldoInfo ? (saldoInfo.nombre||'') : '';
  window['cajaState'+caja] = { codigo, mesa, slot: conf.slot, saldo_inicial: saldoInicial, saldo_actual: saldoActual, nombre };
  setModo(caja, 'tarjeta');
  renderCajaInner(caja);
  showToast('Tarjeta leida con exito para Mesa ' + mesa + ' — Saldo: '+fmt(saldoActual));
  setTimeout(() => {
    const el = document.getElementById(nombre ? 'amount'+caja : 'name'+caja);
    if (el) el.focus();
  }, 100);
}

function setModo(caja, modo) {
  ['tarjeta','manual'].forEach(m => {
    const tab = document.getElementById('modo-tab-'+m+'-'+caja);
    const content = document.getElementById('modo-content-'+m+'-'+caja);
    if (tab) tab.classList.toggle('active', m===modo);
    if (content) content.classList.toggle('active', m===modo);
  });
}

function showTab(id) {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
  document.getElementById('tbtn-'+id).classList.add('active');
  document.getElementById('tab-'+id).classList.add('active');
  if (id === 'config') renderConfigTarjetas();
  if (id === 'custom') buildColorGrid();
}
function activarPresentacion() { document.body.classList.add('modo-presentacion'); showTab('pantalla'); }
function salirPresentacion() { document.body.classList.remove('modo-presentacion'); }
function updateMsg() {
  const val = document.getElementById('msg-input').value.trim();
  document.getElementById('premio-box').textContent = val;
  fetch('/api/state',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({premio:val})});
}

function updateHoraFin() {
  horaFin = document.getElementById('hora-fin-input').value || '05:30';
  ganadorMostrado = false;
  const el = document.getElementById('clock-fin');
  if (el) el.textContent = horaFin;
  fetch('/api/state',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({hora_fin:horaFin})});
}function fmt(n) { return '$'+Number(n).toLocaleString('es-AR',{minimumFractionDigits:0,maximumFractionDigits:0}); }
function showToast(msg, error=false) {
  const t = document.getElementById('toast');
  t.textContent = msg; t.className='toast show'+(error?' error':'');
  setTimeout(()=>t.className='toast', 2800);
}

async function resetNoche() {
  if (!confirm('Resetear todos los consumos? Los saldos de tarjetas vuelven al valor inicial.')) return;
  await fetch('/api/reset',{method:'POST'});
  ganadorMostrado = false;
  knownNames.clear();
  for(let c=1;c<=3;c++){window['cajaState'+c]=null;renderCajaInner(c);}
  await loadData();
  showToast('Noche reseteada');
}

function renderCajaInner(caja) {
  const container = document.getElementById('caja-inner-'+caja);
  const ta = window['cajaState'+caja];
  let tarjetaHTML = '';
  if (ta) {
    const pct = ta.saldo_inicial>0 ? Math.max(0,Math.round((ta.saldo_actual/ta.saldo_inicial)*100)) : 0;
    const sinSaldo = ta.saldo_actual <= 0;
    tarjetaHTML = `<div class="tarjeta-card visible ${sinSaldo?'sin-saldo':''}">
      <div class="tarjeta-top">
        <div><div class="tarjeta-mesa-label">Mesa</div><div class="tarjeta-mesa-num">${ta.mesa}</div></div>
        <div class="tarjeta-saldo-wrap"><div class="tarjeta-saldo-label">Saldo disponible</div><div class="tarjeta-saldo">${fmt(ta.saldo_actual)}</div></div>
      </div>
      <div class="tarjeta-bar-wrap"><div class="tarjeta-bar" style="width:${pct}%"></div></div>
      ${ta.nombre?`<div class="tarjeta-nombre">Cliente: <span>${ta.nombre}</span></div>`:''}
    </div>`;
  }

  container.innerHTML = `
    <div class="caja-header-row">
      <span class="caja-badge">CAJA ${caja}</span>
      <span class="caja-title">Registrar consumo</span>
    </div>
    <div class="modo-tabs">
      <div class="modo-tab ${!ta?'active':''}" id="modo-tab-tarjeta-${caja}" onclick="setModo(${caja},'tarjeta')">▤ Con tarjeta</div>
      <div class="modo-tab" id="modo-tab-manual-${caja}" onclick="setModo(${caja},'manual')">✎ Sin tarjeta</div>
    </div>
    <div class="modo-content active" id="modo-content-tarjeta-${caja}">
      <div class="scan-hint ${!ta?'esperando':''}">
        <span class="scan-icon">▤</span>
        ${ta ? 'Tarjeta activa — pasa otra para cambiar' : 'Pasa la tarjeta por el lector para continuar'}
      </div>
      ${tarjetaHTML}
      <div class="form-card" ${!ta?'style="opacity:.35;pointer-events:none"':''}>
        <label class="field-label">Nombre del cliente</label>
        <input class="field-input" id="name${caja}" type="text" placeholder="Nombre..." autocomplete="off" list="nl${caja}" value="${ta&&ta.nombre?ta.nombre:''}" />
        <datalist id="nl${caja}"></datalist>
        <label class="field-label">Gasto en miles (5 = $5.000)</label>
        <input class="field-input" id="amount${caja}" type="number" min="0" step="1" placeholder="0" />
        <div class="hint-miles" id="hint${caja}">Ingresa el monto en miles</div>
        <div class="btn-row" style="margin-top:4px">
          <button class="btn-add" id="btnadd${caja}" onclick="addTx(${caja},true)" ${!ta?'disabled':''}>+ Agregar</button>
        </div>
      </div>
    </div>
    <div class="modo-content" id="modo-content-manual-${caja}">
      <div class="form-card">
        <label class="field-label">Nombre del cliente</label>
        <input class="field-input" id="mname${caja}" type="text" placeholder="Nombre..." autocomplete="off" list="mnl${caja}" />
        <datalist id="mnl${caja}"></datalist>
        <label class="field-label">Mesa (opcional)</label>
        <input class="field-input" id="mmesa${caja}" type="text" placeholder="Ej: 5" />
        <label class="field-label">Gasto en miles (5 = $5.000)</label>
        <input class="field-input" id="mamount${caja}" type="number" min="0" step="1" placeholder="0" />
        <div class="hint-miles" id="mhint${caja}">Ingresa el monto en miles</div>
        <div class="btn-row" style="margin-top:4px">
          <button class="btn-add" onclick="addTx(${caja},false)">+ Agregar</button>
        </div>
      </div>
    </div>
    <div class="section-label" style="margin-top:16px">Ultimas operaciones</div>
    <div id="txlist${caja}" class="tx-list"></div>
    <div class="caja-total-bar">
      <span class="caja-total-label">Total Caja ${caja}</span>
      <span class="caja-total-val" id="ctotal${caja}">$0</span>
    </div>`;

  const amEl = document.getElementById('amount'+caja);
  const hintEl = document.getElementById('hint'+caja);
  if (amEl && hintEl) {
    amEl.addEventListener('input', () => {
      const v = parseFloat(amEl.value);
      if (v>0){hintEl.textContent='= '+fmt(v*1000);hintEl.className='hint-miles ok';}
      else{hintEl.textContent='Ingresa el monto en miles';hintEl.className='hint-miles';}
    });
  }
  const mamEl = document.getElementById('mamount'+caja);
  const mhintEl = document.getElementById('mhint'+caja);
  if (mamEl && mhintEl) {
    mamEl.addEventListener('input', () => {
      const v = parseFloat(mamEl.value);
      if (v>0){mhintEl.textContent='= '+fmt(v*1000);mhintEl.className='hint-miles ok';}
      else{mhintEl.textContent='Ingresa el monto en miles';mhintEl.className='hint-miles';}
    });
  }
  updateNamelists();
  renderCajaList(caja);
}

async function addTx(caja, conTarjeta) {
  let name, miles, mesa, tarjeta_codigo;
  if (conTarjeta) {
    const ta = window['cajaState'+caja];
    if (!ta) { showToast('Pasa una tarjeta primero', true); return; }
    name = document.getElementById('name'+caja).value.trim();
    miles = parseFloat(document.getElementById('amount'+caja).value);
    mesa = ta.mesa;
    tarjeta_codigo = ta.codigo;
    if (!name) { document.getElementById('name'+caja).focus(); showToast('Falta el nombre', true); return; }
    if (!miles || miles<=0) { document.getElementById('amount'+caja).focus(); showToast('Falta el monto', true); return; }
    const amount = miles*1000;
    if (amount > ta.saldo_actual) { showToast('Saldo insuficiente! Disponible: '+fmt(ta.saldo_actual), true); return; }
    try {
      const res = await fetch('/api/tx',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,amount,caja,mesa,tarjeta_codigo})});
      if (res.ok) {
        ta.saldo_actual = ta.saldo_actual - amount;
        ta.nombre = name;
        window['cajaState'+caja] = ta;
        document.getElementById('amount'+caja).value='';
        showToast(fmt(amount)+' descontado de Mesa '+ta.mesa+' — Saldo restante: '+fmt(ta.saldo_actual));
        await loadData();
        if (window['cajaState'+caja]) window['cajaState'+caja].saldo_actual = ta.saldo_actual;
        renderCajaInner(caja);
        setModo(caja,'tarjeta');
      } else {
        const err = await res.json().catch(()=>({error:'Error del servidor'}));
        showToast(err.error||'Error del servidor', true);
      }
    } catch(e){ showToast('Error de conexion',true); }
  } else {
    name = document.getElementById('mname'+caja).value.trim();
    miles = parseFloat(document.getElementById('mamount'+caja).value);
    mesa = document.getElementById('mmesa'+caja).value.trim();
    tarjeta_codigo = '';
    if (!name) { document.getElementById('mname'+caja).focus(); showToast('Falta el nombre',true); return; }
    if (!miles||miles<=0) { document.getElementById('mamount'+caja).focus(); showToast('Falta el monto',true); return; }
    const amount = miles*1000;
    try {
      const res = await fetch('/api/tx',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,amount,caja,mesa,tarjeta_codigo})});
      if (res.ok) {
        document.getElementById('mamount'+caja).value='';
        showToast('Registrado — '+fmt(amount)+' para '+name);
        await loadData(); renderCajaInner(caja);
        setModo(caja,'manual');
      }
    } catch(e){ showToast('Error de conexion',true); }
  }
}

async function deleteTx(id) {
  await fetch('/api/tx/'+id,{method:'DELETE'});
  await loadData();
}

let lastWinnerTs = 0;

async function loadData() {
  try {
    const [r1,r2,r3] = await Promise.all([fetch('/api/tx'),fetch('/api/tarjetas'),fetch('/api/state')]);
    txData = await r1.json(); tarjetasData = await r2.json();
    const st = await r3.json();
    setStatus(true); render();
    // Sincronizar estado compartido en todas las pantallas
    if (st.hora_fin && st.hora_fin !== horaFin) {
      horaFin = st.hora_fin;
      const hfi = document.getElementById('hora-fin-input');
      if (hfi) hfi.value = horaFin;
      const hfe = document.getElementById('clock-fin');
      if (hfe) hfe.textContent = horaFin;
    }
    if (st.premio !== undefined) {
      const msgEl = document.getElementById('msg-input');
      if (msgEl && msgEl.value !== st.premio) msgEl.value = st.premio;
      const pb = document.getElementById('premio-box');
      if (pb) pb.textContent = st.premio;
    }
    // Mostrar ganador en todas las pantallas si el servidor lo indica
    if (st.winner_show && st.winner_ts && st.winner_ts !== lastWinnerTs) {
      lastWinnerTs = st.winner_ts;
      ganadorMostrado = true;
      mostrarGanador();
    } else if (!st.winner_show && document.getElementById('winner-overlay').classList.contains('show')) {
      document.getElementById('winner-overlay').classList.remove('show');
    }
    for (let c = 1; c <= 3; c++) {
      const ta = window['cajaState'+c];
      if (ta && ta.codigo && tarjetasData[ta.codigo] !== undefined) {
        ta.saldo_actual = tarjetasData[ta.codigo].saldo_actual;
        window['cajaState'+c] = ta;
      }
    }
  } catch(e){ setStatus(false); }
}

async function sincronizarConfTarjetas() {
  const tabAbierta = document.getElementById('tab-config') && document.getElementById('tab-config').classList.contains('active');
  if (tabAbierta) return;
  try {
    const res = await fetch('/api/tarjetas/config');
    if (res.ok) { const d = await res.json(); if (d && d.length) confTarjetas = d; }
  } catch(e){}
}

function setStatus(ok) {
  const el = document.getElementById('status-txt');
  if (ok){el.textContent='Conectado';el.className='status-ok';document.getElementById('last-update').textContent=new Date().toLocaleTimeString('es-AR',{hour:'2-digit',minute:'2-digit',second:'2-digit'});}
  else{el.textContent='Sin conexion...';el.className='status-err';}
}

function render() {
  renderPantalla();
  for(let c=1;c<=3;c++) renderCajaList(c);
  updateNamelists();
}

let knownNames = new Set();
let prevRankOrder = [];

function renderPantalla() {
  const header=document.getElementById('rank-header'), rows=document.getElementById('rank-rows'), empty=document.getElementById('empty-msg');
  const totals={},mesas={};
  txData.forEach(t=>{totals[t.name]=(totals[t.name]||0)+t.amount;if(t.mesa&&!mesas[t.name])mesas[t.name]=t.mesa;});
  const names=Object.keys(totals).sort((a,b)=>totals[b]-totals[a]).slice(0,5);
  if(!names.length){header.style.display='none';rows.innerHTML='';empty.style.display='block';knownNames.clear();prevRankOrder=[];return;}
  header.style.display='grid';empty.style.display='none';

  rows.innerHTML=names.map((name,i)=>{
    const pos=i+1, rc=pos<=3?'rank-'+pos:'';
    const esNuevo = !knownNames.has(name);
    const prevPos = prevRankOrder.indexOf(name);
    let animClass = '';
    if (esNuevo) {
      animClass = 'nueva';
    } else if (prevPos !== -1 && prevPos !== i) {
      animClass = prevPos > i ? 'subio' : 'bajo';
    }
    const esc = (s) => String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
    return `<div class="rank-row ${rc}${animClass?' '+animClass:''}" data-name="${esc(name)}"><div class="col-puesto">#${pos}</div><div class="col-nombre">${esc(name)}</div><div class="col-mesa">${esc(mesas[name]||'—')}</div><div class="col-total">${fmt(totals[name])}</div></div>`;
  }).join('');

  prevRankOrder = [...names];
  knownNames = new Set(names);

  rows.querySelectorAll('.rank-row.nueva, .rank-row.subio, .rank-row.bajo').forEach(el => {
    el.addEventListener('animationend', () => {
      el.classList.remove('nueva','subio','bajo');
    }, {once: true});
  });
}

function renderCajaList(caja) {
  const txs=txData.filter(t=>t.caja===caja).slice().reverse();
  const total=txs.reduce((s,t)=>s+t.amount,0);
  const tel=document.getElementById('ctotal'+caja);if(tel)tel.textContent=fmt(total);
  const list=document.getElementById('txlist'+caja);if(!list)return;
  if(!txs.length){list.innerHTML='<div class="no-tx">Sin operaciones aun</div>';return;}
  list.innerHTML=txs.map(t=>`
    <div class="tx-item">
      <div class="tx-info">
        <div class="tx-name">${t.name}${t.mesa?' <span style="color:#3a3a3a;font-size:11px">M'+t.mesa+'</span>':''}</div>
        <div class="tx-meta">${t.time}</div>
      </div>
      <div class="tx-right"><span class="tx-amount">${fmt(t.amount)}</span><button class="btn-del" onclick="deleteTx(${t.id})">✕</button></div>
    </div>`).join('');
}

function updateNamelists() {
  const names=[...new Set(txData.map(t=>t.name))];
  for(let c=1;c<=3;c++){
    ['nl','mnl'].forEach(prefix=>{
      const dl=document.getElementById(prefix+c);
      if(dl)dl.innerHTML=names.map(n=>`<option value="${n}">`).join('');
    });
  }
}

// CONFIGURACION TARJETAS
function renderConfigTarjetas() {
  const grid=document.getElementById('tarjetas-grid');
  grid.innerHTML=confTarjetas.map((t,i)=>{
    const configurada=t.codigo;
    const saldoInfo=tarjetasData[t.codigo];
    const saldoIni=parseFloat(t.saldo_inicial||0)*1000;
    const saldoAct=saldoInfo!==undefined?saldoInfo.saldo_actual:saldoIni;
    const pct=saldoIni>0?Math.max(0,Math.round((saldoAct/saldoIni)*100)):0;
    const hasPending = pendingCodigos[i] !== undefined;
    return `<div class="tarjeta-conf ${configurada?'configurada':''}" id="tc-${i}">
      <div class="tc-header">
        <span class="tc-num">Tarjeta ${t.slot} — Mesa ${t.slot}</span>
        <div class="tc-btns">
          <span class="tc-status" id="tc-status-${i}" style="${configurada?'color:#3a9a5a':''}">${configurada?'Vinculada':'Sin vincular'}</span>
          <button class="tc-scan-btn" id="scan-btn-${i}" onclick="iniciarScan(${i})">LEER</button>
          <button class="tc-confirm-btn" id="confirm-btn-${i}" onclick="confirmarVinculo(${i})" style="display:${hasPending?'inline-block':'none'}">CONFIRMAR</button>
          <button class="tc-clear-btn" onclick="clearSlot(${i})" title="Borrar tarjeta">✕</button>
        </div>
      </div>
      <div class="tc-field">
        <span class="tc-label">Saldo inicial en miles (50 = $50.000)</span>
        <input class="tc-input" id="tc-saldo-${i}" type="number" placeholder="50 = $50.000" value="${t.saldo_inicial}"
          oninput="confTarjetas[${i}].saldo_inicial=this.value"
          onkeydown="if(event.key==='Enter'){event.preventDefault();const v=this.value;if(v>0){showToast('Monto '+v+'.000 agregado a Tarjeta ${t.slot}');}}" />
      </div>
      <div class="tc-code" id="tc-code-${i}">${hasPending?'Leida: '+pendingCodigos[i]:(t.codigo?'Cod: '+t.codigo:'Presiona LEER y pasa la tarjeta')}</div>
      ${saldoIni>0?`<div class="tc-saldo-bar">
        <div class="tc-saldo-info"><span class="tc-saldo-used">Gastado: ${fmt(saldoIni-saldoAct)}</span><span class="tc-saldo-left">Disponible: ${fmt(saldoAct)}</span></div>
        <div class="tc-bar-wrap"><div class="tc-bar-fill" style="width:${pct}%"></div></div>
      </div>`:''}
    </div>`;
  }).join('');
}

function iniciarScan(idx) {
  if(scanSlotActivo!==null){const pb=document.getElementById('scan-btn-'+scanSlotActivo);if(pb){pb.textContent='LEER';pb.classList.remove('activo');}}
  scanSlotActivo=idx;
  const btn=document.getElementById('scan-btn-'+idx);
  btn.textContent='ESPERANDO...';btn.classList.add('activo');
  showToast('Pasa la tarjeta por el lector');
  setTimeout(()=>{if(scanSlotActivo===idx){scanSlotActivo=null;btn.textContent='LEER';btn.classList.remove('activo');}},10000);
}
function clearSlot(idx){confTarjetas[idx].codigo='';renderConfigTarjetas();}

async function guardarTarjetas() {
  try {
    const res=await fetch('/api/tarjetas/config',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(confTarjetas)});
    if(res.ok){showToast('Configuracion guardada');await loadData();renderConfigTarjetas();}
    else{
      const err=await res.json();
      showToast(err.error||'Error al guardar',true);
    }
  } catch(e){showToast('Error al guardar',true);}
}
async function limpiarTarjetas() {
  if(!confirm('Limpiar toda la configuracion?'))return;
  confTarjetas=Array.from({length:30},(_,i)=>({slot:i+1,codigo:'',saldo_inicial:''}));
  await fetch('/api/tarjetas/limpiar',{method:'POST'});
  renderConfigTarjetas();showToast('Tarjetas limpiadas');
}

async function cargarConfTarjetas() {
  try{const res=await fetch('/api/tarjetas/config');if(res.ok){const d=await res.json();if(d&&d.length)confTarjetas=d;}}catch(e){}
}

// Init
buildColorGrid();
cargarPersonalizacionGuardada();
for(let c=1;c<=3;c++) renderCajaInner(c);
cargarConfTarjetas().then(()=>{loadData();setInterval(loadData,2000);setInterval(sincronizarConfTarjetas,120000);});
</script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/api/tx', methods=['GET'])
def get_tx():
    with lock:
        data = load_data()
    return jsonify(data['transactions'])

@app.route('/api/tx', methods=['POST'])
def add_tx():
    try:
        with lock:
            data = load_data()
            body = request.get_json()
            if not body or 'name' not in body or 'amount' not in body or 'caja' not in body:
                return jsonify({'ok': False, 'error': 'Faltan campos requeridos'}), 400
            amount = float(body['amount'])
            codigo = str(body.get('tarjeta_codigo',''))
            if codigo:
                if 'tarjetas' not in data: data['tarjetas'] = {}
                if codigo not in data['tarjetas']:
                    conf_list = data.get('tarjetas_conf', [])
                    conf = next((t for t in conf_list if t.get('codigo')==codigo), None)
                    try:
                        saldo_ini = float(conf['saldo_inicial'])*1000 if conf and conf.get('saldo_inicial') not in ('', None) else 0
                    except (ValueError, TypeError):
                        saldo_ini = 0
                    data['tarjetas'][codigo] = {'saldo_actual': saldo_ini, 'nombre': str(body['name'])}
                saldo_disponible = data['tarjetas'][codigo]['saldo_actual']
                if saldo_disponible < amount:
                    return jsonify({'ok': False, 'error': 'Saldo insuficiente. Disponible: $' + str(int(saldo_disponible))}), 400
            data['tx_id_counter'] += 1
            tx = {
                'id': data['tx_id_counter'],
                'name': str(body['name']),
                'amount': amount,
                'caja': int(body['caja']),
                'mesa': str(body.get('mesa','')),
                'tarjeta_codigo': codigo,
                'time': datetime.now().strftime('%H:%M')
            }
            data['transactions'].append(tx)
            if codigo:
                data['tarjetas'][codigo]['saldo_actual'] -= amount
                data['tarjetas'][codigo]['nombre'] = tx['name']
            save_data(data)
        return jsonify({'ok': True})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 500

@app.route('/api/tx/<int:tid>', methods=['DELETE'])
def delete_tx(tid):
    with lock:
        data = load_data()
        tx = next((t for t in data['transactions'] if t['id']==tid), None)
        if tx:
            codigo = tx.get('tarjeta_codigo','')
            if codigo and 'tarjetas' in data and codigo in data['tarjetas']:
                data['tarjetas'][codigo]['saldo_actual'] += tx['amount']
            data['transactions'] = [t for t in data['transactions'] if t['id']!=tid]
            save_data(data)
    return jsonify({'ok': True})

@app.route('/api/tarjetas', methods=['GET'])
def get_tarjetas():
    with lock:
        data = load_data()
    return jsonify(data.get('tarjetas', {}))

@app.route('/api/tarjetas/config', methods=['GET'])
def get_tarjetas_conf():
    with lock:
        data = load_data()
    return jsonify(data.get('tarjetas_conf', []))

@app.route('/api/tarjetas/config', methods=['POST'])
def set_tarjetas_conf():
    try:
        with lock:
            data = load_data()
            conf = request.get_json()
            if not conf:
                return jsonify({'ok': False, 'error': 'Configuracion invalida'}), 400
            codigos_vistos = {}
            for t in conf:
                codigo = t.get('codigo','')
                if codigo:
                    if codigo in codigos_vistos:
                        slot_anterior = codigos_vistos[codigo]
                        return jsonify({'ok': False, 'error': f'La tarjeta ya esta asignada a Mesa {slot_anterior}'}), 400
                    codigos_vistos[codigo] = t.get('slot', '?')
            conf_vieja = {t.get('codigo',''): t for t in data.get('tarjetas_conf', []) if t.get('codigo','')}
            data['tarjetas_conf'] = conf
            if 'tarjetas' not in data: data['tarjetas'] = {}
            for t in conf:
                codigo = t.get('codigo','')
                if codigo and t.get('saldo_inicial'):
                    nuevo_saldo_ini = float(t['saldo_inicial'])*1000
                    if codigo not in data['tarjetas']:
                        data['tarjetas'][codigo] = {'saldo_actual': nuevo_saldo_ini, 'nombre':''}
                    else:
                        old_conf = conf_vieja.get(codigo)
                        old_ini = float(old_conf['saldo_inicial'])*1000 if old_conf and old_conf.get('saldo_inicial') else None
                        if old_ini is not None and old_ini != nuevo_saldo_ini:
                            gastado = old_ini - data['tarjetas'][codigo]['saldo_actual']
                            nuevo_saldo_act = max(0, nuevo_saldo_ini - gastado)
                            data['tarjetas'][codigo]['saldo_actual'] = nuevo_saldo_act
                        elif old_ini is None:
                            data['tarjetas'][codigo]['saldo_actual'] = nuevo_saldo_ini
            save_data(data)
        return jsonify({'ok': True})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 500

@app.route('/api/tarjetas/limpiar', methods=['POST'])
def limpiar_tarjetas():
    with lock:
        data = load_data()
        data['tarjetas_conf'] = []
        data['tarjetas'] = {}
        save_data(data)
    return jsonify({'ok': True})

@app.route('/api/reset', methods=['POST'])
def reset():
    with lock:
        data = load_data()
        data['transactions'] = []
        data['tx_id_counter'] = 0
        conf_list = data.get('tarjetas_conf', [])
        data['tarjetas'] = {}
        for t in conf_list:
            codigo = t.get('codigo','')
            if codigo and t.get('saldo_inicial'):
                data['tarjetas'][codigo] = {'saldo_actual': float(t['saldo_inicial'])*1000, 'nombre':''}
        save_data(data)
    return jsonify({'ok': True})

@app.route('/api/state', methods=['GET'])
def get_state():
    return jsonify(_state)

@app.route('/api/state', methods=['POST'])
def set_state():
    import time
    body = request.get_json() or {}
    with lock:
        if 'hora_fin' in body: _state['hora_fin'] = str(body['hora_fin'])
        if 'premio' in body: _state['premio'] = str(body['premio'])
    return jsonify({'ok': True})

@app.route('/api/winner/show', methods=['POST'])
def winner_show():
    import time
    with lock:
        _state['winner_show'] = True
        _state['winner_ts'] = int(time.time() * 1000)
    return jsonify({'ok': True})

@app.route('/api/winner/hide', methods=['POST'])
def winner_hide():
    with lock:
        _state['winner_show'] = False
    return jsonify({'ok': True})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=False)
