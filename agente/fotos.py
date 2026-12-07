# -*- coding: utf-8 -*-
"""Seleção MANUAL das fotos das casas: a agência só usa as fotos marcadas para usar.

    python -m agente.fotos                    # gera e abre relatorios/fotos.html (todas as fotos das casas)
    python -m agente.fotos usar ARQ...        # volta a usar
    python -m agente.fotos nao-usar ARQ...    # a agência para de usar (o arquivo NÃO é apagado)
    python -m agente.fotos lista              # resumo

Na página você clica em cada foto para marcar Usar / Não usar e ela monta o comando para colar no PowerShell.
"""
import html
import sys
import webbrowser
from datetime import date

from .config import DADOS, RAIZ, gravar_json, ler_json

CATALOGO = DADOS / "catalogo_fotos.json"
PAGINA = RAIZ / "relatorios" / "fotos.html"
NOMES = {"casa-terracota": "Casa Terracota", "casa-frida": "Casa Frida", "casa-azul": "Casa Azul"}


def em_uso(foto):
    return foto.get("usar", True)


def _marcar(nomes, valor):
    cat = ler_json(CATALOGO, [])
    por_nome = {f["arquivo"]: f for f in cat}
    faltam = [n for n in nomes if n not in por_nome]
    if faltam:
        sys.exit("Não estão no catálogo: " + ", ".join(faltam))
    for n in nomes:
        f = por_nome[n]
        if valor:
            f.pop("usar", None)
            f.pop("fora_desde", None)
        else:
            f["usar"], f["fora_desde"] = False, date.today().isoformat()
        print(f"  {'usar' if valor else 'não usar'}: {n}")
    gravar_json(CATALOGO, cat)


def lista():
    cat = ler_json(CATALOGO, [])
    for casa, nome in NOMES.items():
        fs = [f for f in cat if f["casa"] == casa]
        fora = [f["arquivo"] for f in fs if not em_uso(f)]
        print(f"{nome}: {len(fs) - len(fora)} em uso, {len(fora)} fora" + (": " + ", ".join(fora) if fora else ""))


def pagina(abrir=True):
    cat = ler_json(CATALOGO, [])
    blocos = []
    for casa, nome in NOMES.items():
        cards = []
        for f in sorted((f for f in cat if f["casa"] == casa), key=lambda f: f["arquivo"]):
            a = html.escape(f["arquivo"])
            usa = em_uso(f)
            cards.append(f'''
<div class="card {'sim' if usa else 'nao'}" data-arq="{a}" data-orig="{'1' if usa else '0'}">
  <img src="../midia/fotos/{a}" loading="lazy">
  <div class="info"><b class="est"></b> <span class="lupa" title="ampliar">⤢</span>
    <div class="desc">{html.escape(f.get('descricao', ''))}</div><div class="nome">{a}</div></div>
</div>''')
        blocos.append(f'<h2>{nome}</h2><div class="grid">{"".join(cards)}</div>')
    doc = f'''<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Fotos das casas — o que a agência pode usar</title>
<style>
body{{font-family:Inter,system-ui,sans-serif;background:#FAF6F0;color:#2b2118;margin:0;padding:24px 24px 200px}}
h1,h2{{font-family:Fraunces,Georgia,serif;font-weight:600}} h1{{margin:0 0 4px}} h2{{margin:28px 0 10px}}
p.sub{{margin:0;color:#6b5a4a}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px}}
.card{{background:#fff;border-radius:14px;overflow:hidden;box-shadow:0 1px 4px #0002;border:4px solid #2f8f4e;cursor:pointer;user-select:none}}
.card.nao{{border-color:#B04A26}} .card.nao img{{opacity:.35;filter:grayscale(1)}}
.card img{{width:100%;height:260px;object-fit:cover;display:block;background:#ddd}}
.info{{padding:8px 12px 10px;position:relative}} .est{{font-size:14px}} .card.sim .est{{color:#2f8f4e}} .card.nao .est{{color:#B04A26}}
.lupa{{position:absolute;right:12px;top:6px;font-size:18px;color:#6b5a4a;cursor:zoom-in}}
.desc{{font-size:13px;color:#6b5a4a;margin-top:4px}} .nome{{font-size:11px;color:#aaa;margin-top:4px}}
#saida{{position:fixed;left:0;right:0;bottom:0;background:#2b2118;color:#FAF6F0;padding:14px 24px}}
#saida pre{{white-space:pre-wrap;max-height:110px;overflow:auto;background:#0003;padding:8px;border-radius:8px;font-size:12px;margin:8px 0}}
button{{background:#C98A1B;color:#fff;border:0;border-radius:8px;padding:8px 14px;font-weight:600;cursor:pointer}}
#zoom{{position:fixed;inset:0;background:#000d;display:none;align-items:center;justify-content:center;z-index:9}}
#zoom img{{max-width:95vw;max-height:95vh}}
</style></head><body>
<h1>Fotos das casas</h1>
<p class="sub">Clique na foto para alternar entre <b style="color:#2f8f4e">Usar</b> e <b style="color:#B04A26">Não usar</b>.
Use ⤢ para ampliar. Nenhum arquivo é apagado: a foto só sai da lista da agência e pode voltar depois.</p>
{''.join(blocos)}
<div id="saida"><b id="resumo"></b> <button id="copiar">Copiar comando</button>
<pre id="cmd"></pre><small>Cole no PowerShell dentro da pasta INSTAGRAM (ou me mande o comando no chat).</small></div>
<div id="zoom"></div>
<script>
const q = s => "'" + s.replace(/'/g, "''") + "'";
function atualiza() {{
  const sai = [], volta = [];
  document.querySelectorAll('.card').forEach(c => {{
    const usa = c.classList.contains('sim');
    c.querySelector('.est').textContent = usa ? 'Usar' : 'Não usar';
    if (!usa && c.dataset.orig === '1') sai.push(c.dataset.arq);
    if (usa && c.dataset.orig === '0') volta.push(c.dataset.arq);
  }});
  const l = [];
  if (sai.length) l.push('python -m agente.fotos nao-usar ' + sai.map(q).join(' '));
  if (volta.length) l.push('python -m agente.fotos usar ' + volta.map(q).join(' '));
  document.getElementById('cmd').textContent = l.join('\\n') || '(nenhuma mudança ainda)';
  const fora = document.querySelectorAll('.card.nao').length;
  document.getElementById('resumo').textContent = (document.querySelectorAll('.card').length - fora) + ' em uso · ' + fora + ' fora';
}}
const z = document.getElementById('zoom');
document.querySelectorAll('.card').forEach(c => c.onclick = e => {{
  if (e.target.classList.contains('lupa')) {{
    z.innerHTML = ''; z.appendChild(c.querySelector('img').cloneNode()); z.style.display = 'flex'; return; }}
  c.classList.toggle('sim'); c.classList.toggle('nao'); atualiza(); }});
z.onclick = () => z.style.display = 'none';
document.getElementById('copiar').onclick = () => navigator.clipboard.writeText(document.getElementById('cmd').textContent);
atualiza();
</script></body></html>'''
    PAGINA.parent.mkdir(parents=True, exist_ok=True)
    PAGINA.write_text(doc, encoding="utf-8")
    print(f"Página de seleção: {PAGINA}")
    if abrir:
        webbrowser.open(PAGINA.as_uri())


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if not a or a[0] == "pagina":
        pagina(abrir="--sem-abrir" not in a)
    elif a[0] == "usar" and a[1:]:
        _marcar(a[1:], True)
    elif a[0] == "nao-usar" and a[1:]:
        _marcar(a[1:], False)
    elif a[0] == "lista":
        lista()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
