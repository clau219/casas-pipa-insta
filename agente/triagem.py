# -*- coding: utf-8 -*-
"""Triagem MANUAL do banco de imagens: nada vai para a agência sem você aprovar.

    python -m agente.triagem                 # gera e abre relatorios/triagem.html (fotos e vídeos pendentes)
    python -m agente.triagem aprovar ARQ...  # aprova (a agência passa a usar)
    python -m agente.triagem recusar ARQ...  # recusa: apaga o arquivo, guarda o registro p/ não baixar de novo
    python -m agente.triagem descrever ARQ "nova descrição"
    python -m agente.triagem lista           # resumo por status

Na página você marca Aprovar / Recusar em cada item, pode corrigir a descrição, e ela monta os comandos para
colar no PowerShell.
"""
import html
import json
import sys
import webbrowser
from datetime import date

from .config import DADOS, RAIZ, TERCEIROS, gravar_json, ler_json

REGISTRO = DADOS / "terceiros.json"
PAGINA = RAIZ / "relatorios" / "triagem.html"


def _reg():
    r = ler_json(REGISTRO, {}) or {}
    r.setdefault("midias", [])
    return r


def _achar(reg, nomes):
    por_nome = {m["arquivo"]: m for m in reg["midias"]}
    faltam = [n for n in nomes if n not in por_nome]
    if faltam:
        sys.exit("Não estão no registro: " + ", ".join(faltam))
    return [por_nome[n] for n in nomes]


def aprovar(nomes):
    reg = _reg()
    for m in _achar(reg, nomes):
        if not (TERCEIROS / m["arquivo"]).is_file():
            print(f"  sem arquivo, pulei: {m['arquivo']}")
            continue
        m["status"], m["decidido_em"] = "aprovado", date.today().isoformat()
        print(f"  aprovado: {m['arquivo']}")
    gravar_json(REGISTRO, reg)


def recusar(nomes):
    reg = _reg()
    for m in _achar(reg, nomes):
        m["status"], m["decidido_em"] = "recusado", date.today().isoformat()
        (TERCEIROS / m["arquivo"]).unlink(missing_ok=True)
        print(f"  recusado (arquivo apagado): {m['arquivo']}")
    gravar_json(REGISTRO, reg)


def descrever(nome, texto):
    reg = _reg()
    _achar(reg, [nome])[0]["descricao"] = texto
    gravar_json(REGISTRO, reg)
    print(f"  descrição atualizada: {nome}")


def lista():
    reg = _reg()
    for st in ("pendente", "aprovado", "recusado"):
        itens = [m for m in reg["midias"] if m.get("status", "aprovado") == st]
        print(f"{st}: {len(itens)}")
        for m in itens:
            print(f"   {m['arquivo']}")


def pagina(abrir=True):
    reg = _reg()
    itens = [m for m in reg["midias"]
             if m.get("status", "aprovado") in ("pendente", "aprovado") and (TERCEIROS / m["arquivo"]).is_file()]
    itens.sort(key=lambda m: (m.get("status") != "pendente", m["arquivo"]))
    cards = []
    for m in itens:
        rel = "../midia/terceiros/" + m["arquivo"]
        midia = (f'<video src="{html.escape(rel)}" muted loop autoplay playsinline></video>'
                 if m["arquivo"].lower().endswith((".mp4", ".mov")) else
                 f'<img src="{html.escape(rel)}" loading="lazy">')
        fonte = m.get("fonte") or "criador (autorização)"
        lic = m.get("licenca") or f'autorizado em {m.get("autorizado_em", "?")}'
        ja = m.get("status") == "aprovado"
        cards.append(f'''
<div class="card{' ok' if ja else ''}" data-arq="{html.escape(m['arquivo'])}">
  {midia}
  <div class="info">
    <div class="meta">{html.escape(m.get('autor', ''))} · {html.escape(fonte)} · {html.escape(lic)}
      {'<a href="' + html.escape(m['pagina']) + '" target="_blank">original</a>' if m.get('pagina') else ''}</div>
    <textarea>{html.escape(m.get('descricao', ''))}</textarea>
    <div class="bt">
      <label><input type="radio" name="{html.escape(m['arquivo'])}" value="aprovar"{' checked' if ja else ''}> Aprovar</label>
      <label><input type="radio" name="{html.escape(m['arquivo'])}" value="recusar"> Recusar</label>
      <label><input type="radio" name="{html.escape(m['arquivo'])}" value=""{'' if ja else ' checked'}> Depois</label>
    </div>
    <div class="nome">{html.escape(m['arquivo'])}{' · <b>já aprovado</b>' if ja else ''}</div>
  </div>
</div>''')
    originais = json.dumps({m["arquivo"]: m.get("descricao", "") for m in itens}, ensure_ascii=False)
    doc = f'''<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Triagem do banco de imagens — Casas em Pipa</title>
<style>
body{{font-family:Inter,system-ui,sans-serif;background:#FAF6F0;color:#2b2118;margin:0;padding:24px 24px 220px}}
h1{{font-family:Fraunces,Georgia,serif;font-weight:600;margin:0 0 4px}} p.sub{{margin:0 0 20px;color:#6b5a4a}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:18px}}
.card{{background:#fff;border-radius:14px;overflow:hidden;box-shadow:0 1px 4px #0002;border:3px solid transparent}}
.card.sim{{border-color:#2f8f4e}} .card.nao{{border-color:#B04A26;opacity:.45}} .card.ok{{border-color:#2f8f4e}}
.card img,.card video{{width:100%;height:230px;object-fit:cover;display:block;background:#ddd;cursor:zoom-in}}
.info{{padding:10px 12px}} .meta{{font-size:12px;color:#6b5a4a}} .meta a{{color:#2A6585}}
textarea{{width:100%;box-sizing:border-box;margin:8px 0;font:13px Inter,system-ui;border:1px solid #ddd;border-radius:8px;padding:6px;height:52px}}
.bt{{display:flex;gap:14px;font-size:14px}} .nome{{font-size:11px;color:#999;margin-top:6px;word-break:break-all}}
#saida{{position:fixed;left:0;right:0;bottom:0;background:#2b2118;color:#FAF6F0;padding:14px 24px}}
#saida pre{{white-space:pre-wrap;max-height:120px;overflow:auto;background:#0003;padding:8px;border-radius:8px;font-size:12px;margin:8px 0}}
button{{background:#C98A1B;color:#fff;border:0;border-radius:8px;padding:8px 14px;font-weight:600;cursor:pointer}}
#zoom{{position:fixed;inset:0;background:#000d;display:none;align-items:center;justify-content:center;z-index:9}}
#zoom img,#zoom video{{max-width:95vw;max-height:95vh}}
</style></head><body>
<h1>Triagem do banco de imagens</h1>
<p class="sub">{len(itens)} itens ({sum(1 for m in itens if m.get("status") == "pendente")} pendentes). Nada vai para a agência sem
"Aprovar". Clique na imagem para ampliar; corrija a descrição se precisar (a agência usa esse texto para escolher a foto).</p>
<div class="grid">{''.join(cards)}</div>
<div id="saida"><b id="resumo"></b> <button id="copiar">Copiar comandos</button>
<pre id="cmd"></pre><small>Cole no PowerShell dentro da pasta INSTAGRAM. Depois rode de novo
<code>python -m agente.triagem</code> para ver o que sobrou.</small></div>
<div id="zoom"></div>
<script>
const ORIG = {originais};
const q = s => "'" + s.replace(/'/g, "''") + "'";
function atualiza() {{
  const ap = [], rc = [], ds = [];
  document.querySelectorAll('.card').forEach(c => {{
    const a = c.dataset.arq, v = (c.querySelector('input:checked') || {{}}).value || '';
    c.classList.toggle('sim', v === 'aprovar'); c.classList.toggle('nao', v === 'recusar');
    if (v === 'aprovar' && !c.classList.contains('ok')) ap.push(a);
    if (v === 'recusar') rc.push(a);
    const t = c.querySelector('textarea').value.trim();
    if (v !== 'recusar' && t !== ORIG[a]) ds.push('python -m agente.triagem descrever ' + q(a) + ' ' + q(t));
  }});
  const linhas = [...ds];
  if (ap.length) linhas.push('python -m agente.triagem aprovar ' + ap.map(q).join(' '));
  if (rc.length) linhas.push('python -m agente.triagem recusar ' + rc.map(q).join(' '));
  document.getElementById('cmd').textContent = linhas.join('\\n') || '(marque Aprovar ou Recusar nos itens)';
  document.getElementById('resumo').textContent = ap.length + ' para aprovar · ' + rc.length + ' para recusar · ' + ds.length + ' descrições editadas';
}}
document.addEventListener('change', atualiza); document.addEventListener('input', atualiza);
document.getElementById('copiar').onclick = () => navigator.clipboard.writeText(document.getElementById('cmd').textContent);
const z = document.getElementById('zoom');
document.querySelectorAll('.card img, .card video').forEach(e => e.onclick = () => {{
  z.innerHTML = ''; z.appendChild(e.cloneNode()); z.style.display = 'flex'; }});
z.onclick = () => z.style.display = 'none';
atualiza();
</script></body></html>'''
    PAGINA.parent.mkdir(parents=True, exist_ok=True)
    PAGINA.write_text(doc, encoding="utf-8")
    print(f"Página de triagem: {PAGINA}")
    if abrir:
        webbrowser.open(PAGINA.as_uri())


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if not a or a[0] == "pagina":
        pagina(abrir="--sem-abrir" not in a)
    elif a[0] == "aprovar" and a[1:]:
        aprovar(a[1:])
    elif a[0] == "recusar" and a[1:]:
        recusar(a[1:])
    elif a[0] == "descrever" and len(a) == 3:
        descrever(a[1], a[2])
    elif a[0] == "lista":
        lista()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
