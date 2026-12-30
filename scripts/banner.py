"""Inline the shared coastal illustration so GitHub can render it without external requests."""
from media import ROOT
art = (ROOT/"assets/coast.svg").read_text().replace("<svg ", '<svg x="540" width="660" height="344" ', 1)
banner = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 344" role="img" aria-label="NucHRA Academy">
<rect width="1200" height="344" fill="#0a2942"/>
{art}
<linearGradient id="fade"><stop stop-color="#0a2942"/><stop offset="1" stop-color="#0a2942" stop-opacity="0"/></linearGradient>
<rect x="540" width="245" height="344" fill="url(#fade)"/>
<g font-family="Arial, sans-serif" fill="#fcfffd">
<path d="M59 78h34" stroke="#59ddc3" stroke-width="4"/>
<text x="106" y="84" font-size="16" fill="#7fedd2" letter-spacing="3">OPEN VIDEO LIBRARY</text>
<text x="54" y="172" font-weight="bold" font-size="65" letter-spacing="-2">NucHRA Academy</text>
<text x="58" y="223" font-size="24">Visualizing Nuclear Human Reliability Analysis</text>
<text x="58" y="274" font-size="19" fill="#91e7d9" letter-spacing="3">核电人因可靠性开放课堂</text>
</g></svg>'''
(ROOT/"assets/banner.svg").write_text(banner+"\n")
