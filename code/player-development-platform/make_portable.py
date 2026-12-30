"""Bundle the Vite output, the bullpen study, the arsenal lab and the prospect lab into one file usable via file://."""
import json,re
from pathlib import Path
dist=Path(__file__).resolve().parent/'dist'
html=(dist/'index.html').read_text()
def asset(path):
    file=(dist/path).resolve()
    if not file.is_relative_to(dist) or not file.is_file(): raise FileNotFoundError(path)
    return file.read_text()
js_paths=re.findall(r'<script[^>]+src="([^"]+)"[^>]*></script>',html)
css_paths=re.findall(r'<link rel="stylesheet"[^>]+href="([^"]+)"[^>]*>',html)
assert len(js_paths)==1 and len(css_paths)>0
js=asset(js_paths[0])
css='\n'.join(map(asset,css_paths))
html=re.sub(r'<script[^>]+src="([^"]+)"[^>]*></script>', '',html)
html=re.sub(r'<link rel="stylesheet"[^>]+href="([^"]+)"[^>]*>', '',html)
def embed(name): return json.dumps(asset(name),ensure_ascii=False).replace('<',r'\u003c')
study=embed("bullpen-study.html")
arsenal=embed("arsenal-lab.html")
prospects=embed("prospect-lab.html")
html=html.replace('</head>','<style>'+css+'</style></head>')
js=js.replace('</script',r'<\/script')
html=html.replace('</body>', '<script type="application/json" id="pdp-study">'+study+'</script><script type="application/json" id="pdp-arsenal">'+arsenal+'</script><script type="application/json" id="pdp-prospects">'+prospects+'</script><script type="module">'+js+'</script></body>')
(dist/'player-development-3.5.html').write_text(html,encoding='utf-8')
