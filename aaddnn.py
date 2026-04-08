#!/usr/bin/env python3
# aaddnn.py - Generador de cursos AADDNN (versión final sin número de temas)
import sys, json, re
from pathlib import Path

def convertir_a_txt(ruta):
    if ruta.endswith('.txt'):
        with open(ruta, 'r', encoding='utf-8') as f:
            return f.read()
    elif ruta.endswith('.pdf'):
        try:
            import fitz
            texto = ""
            doc = fitz.open(ruta)
            for page in doc:
                texto += page.get_text()
            doc.close()
            return texto
        except ImportError:
            print("❌ Instale pymupdf: pip install pymupdf")
            sys.exit(1)
    else:
        raise ValueError("Formato no soportado. Use PDF o TXT.")

def extraer_estructura(texto):
    lineas = texto.split('\n')
    estructura = {
        "pnf": "Informática",
        "trayectos": [{
            "nombre": "Proyecto Sociotecnológico III",
            "semestres": [{
                "nombre": "Periodo 2026-1",
                "clases": []
            }]
        }]
    }
    patron_momento = re.compile(r'^MOMENTO\s+([IVXLCDM]+)\s*:?\s*(.*)', re.IGNORECASE)
    patron_tema = re.compile(r'^(\d+\.\d+)\s+(.+)')
    clases = []
    clase_actual = None
    tema_actual = None
    buffer = []
    en_tema = False
    for linea in lineas:
        linea = linea.strip()
        if not linea:
            continue
        m_momento = patron_momento.match(linea)
        if m_momento:
            if en_tema and tema_actual and buffer:
                tema_actual["consideraciones"] = " ".join(buffer).strip()
                buffer = []
                en_tema = False
            num = m_momento.group(1)
            resto = m_momento.group(2).strip()
            nombre_clase = f"MOMENTO {num}: {resto}" if resto else f"MOMENTO {num}"
            nombre_clase = re.sub(r'\s+', ' ', nombre_clase)
            existente = next((c for c in clases if c["nombre"] == nombre_clase), None)
            if existente:
                clase_actual = existente
            else:
                clase_actual = {"nombre": nombre_clase, "temas": []}
                clases.append(clase_actual)
            tema_actual = None
            en_tema = False
            continue
        m_tema = patron_tema.match(linea)
        if m_tema and clase_actual is not None:
            if en_tema and tema_actual and buffer:
                tema_actual["consideraciones"] = " ".join(buffer).strip()
                buffer = []
            num_tema = m_tema.group(1)
            titulo = m_tema.group(2).strip()
            titulo = re.sub(r'\s+', ' ', titulo)
            tema_actual = {"nombre": f"{num_tema} {titulo}", "consideraciones": "", "citas": []}
            clase_actual["temas"].append(tema_actual)
            en_tema = True
            continue
        if en_tema and tema_actual is not None:
            if len(linea) > 1:
                buffer.append(linea)
    if en_tema and tema_actual and buffer:
        tema_actual["consideraciones"] = " ".join(buffer).strip()
    estructura["trayectos"][0]["semestres"][0]["clases"] = clases
    return estructura

def generar_json(estructura, destino):
    ruta_json = destino / "estructura.json"
    with open(ruta_json, "w", encoding="utf-8") as f:
        json.dump(estructura, f, indent=2, ensure_ascii=False)
    print(f"✅ estructura.json guardado en {ruta_json}")

def generar_html(destino, estructura, titulo="SGO/PIU – Sistema de Gestión de Proyectos Integrales Universitarios"):
    html_content = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=yes">
    <title>{titulo}</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css">
    <link href="https://fonts.googleapis.com/css2?family=Inter:opsz,wght@14..32,300;14..32,400;14..32,600;14..32,700&display=swap" rel="stylesheet">
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Inter', sans-serif; background: #0a0c12; color: #eef5ff; transition: background 0.2s; overflow-x: hidden; }}
        body.light {{ background: #f4f7fc; color: #1a2a3a; }}
        .app {{ display: flex; min-height: 100vh; }}
        .sidebar {{ width: 320px; background: rgba(18, 22, 35, 0.95); backdrop-filter: blur(4px); border-right: 1px solid rgba(0,255,255,0.2); position: fixed; top: 0; left: 0; bottom: 0; overflow-y: auto; z-index: 20; transition: transform 0.3s; box-shadow: 4px 0 20px rgba(0,0,0,0.5); }}
        body.light .sidebar {{ background: rgba(245, 248, 255, 0.95); border-right-color: rgba(0,150,200,0.3); }}
        .sidebar-toggle {{ display: none; position: fixed; bottom: 20px; left: 20px; z-index: 30; background: #00ccdd; border: none; border-radius: 40px; padding: 12px 16px; color: #0a0c12; font-weight: bold; cursor: pointer; box-shadow: 0 0 12px cyan; }}
        @media (max-width: 768px) {{
            .sidebar {{ transform: translateX(-100%); width: 280px; }}
            .sidebar.open {{ transform: translateX(0); }}
            .sidebar-toggle {{ display: flex; align-items: center; gap: 8px; }}
            .main-content {{ margin-left: 0 !important; }}
        }}
        .sidebar-header {{ padding: 24px 20px; border-bottom: 1px solid rgba(0,255,200,0.2); margin-bottom: 20px; }}
        .sidebar-header h2 {{ font-size: 1.5rem; background: linear-gradient(135deg, #aaffdd, #33ccff); -webkit-background-clip: text; background-clip: text; color: transparent; }}
        .nav-tree {{ padding: 0 12px 30px 12px; }}
        .semestre-item {{ margin-bottom: 20px; }}
        .semestre-title {{ font-weight: 700; font-size: 1rem; color: #88ddff; cursor: pointer; display: flex; justify-content: space-between; padding: 8px; border-radius: 12px; background: rgba(0,255,200,0.05); }}
        body.light .semestre-title {{ color: #0077aa; }}
        .clase-list {{ margin-left: 16px; margin-top: 8px; display: none; }}
        .clase-list.open {{ display: block; }}
        .clase-item {{
            padding: 6px 12px;
            margin: 4px 0;
            border-radius: 20px;
            cursor: pointer;
            font-size: 0.85rem;
            display: block;
            word-break: break-word;
            white-space: normal;
        }}
        .clase-titulo {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-weight: 500;
        }}
        .clase-item:hover {{
            background: rgba(0,200,255,0.2);
        }}
        .clase-item.active {{
            background: #00aacc40;
            border-left: 3px solid cyan;
        }}
        .tema-sublist {{
            margin-left: 28px;
            margin-top: 8px;
            display: none;
        }}
        .tema-sublist.open {{
            display: block;
        }}
        .tema-subitem {{
            padding: 6px 12px;
            margin: 4px 0;
            border-radius: 16px;
            cursor: pointer;
            font-size: 0.8rem;
            word-break: break-word;
            white-space: normal;
            line-height: 1.3;
        }}
        .tema-subitem:hover {{
            background: rgba(0,200,255,0.3);
        }}
        .tema-subitem.active {{
            background: #00aacc60;
        }}
        .main-content {{ flex: 1; margin-left: 320px; padding: 20px 30px 80px 30px; transition: margin-left 0.2s; }}
        @media (max-width: 768px) {{ .main-content {{ margin-left: 0; padding: 20px 16px; }} }}
        .top-bar {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; margin-bottom: 30px; border-bottom: 1px solid #2a3344; padding-bottom: 16px; }}
        .user-area {{ display: flex; gap: 15px; align-items: center; flex-wrap: wrap; }}
        .cedula-input {{ background: #1e2538; border: 1px solid #33ccff; padding: 8px 14px; border-radius: 40px; color: white; font-family: monospace; }}
        body.light .cedula-input {{ background: #eef2fa; color: #111; }}
        button {{ background: #00aacc; border: none; padding: 8px 18px; border-radius: 30px; font-weight: 600; cursor: pointer; transition: 0.1s; }}
        button:hover {{ background: #22ddff; transform: scale(0.97); }}
        .progress-bar-container {{ background: #2a2f3f; border-radius: 20px; height: 8px; width: 180px; overflow: hidden; }}
        .progress-fill {{ background: #0ff; width: 0%; height: 100%; transition: width 0.2s; }}
        .card-tema {{ background: rgba(20, 30, 45, 0.7); border-radius: 28px; padding: 28px; margin-top: 20px; border: 1px solid rgba(0,255,200,0.2); backdrop-filter: blur(2px); }}
        body.light .card-tema {{ background: rgba(240, 248, 255, 0.9); border-color: #88ccff; }}
        .consideraciones {{ margin-top: 20px; padding: 16px; background: #0f172a; border-radius: 20px; border-left: 6px solid cyan; }}
        body.light .consideraciones {{ background: #eef3fc; }}
        .completado-check {{ margin-top: 25px; display: flex; align-items: center; gap: 12px; }}
        footer {{ text-align: center; margin-top: 60px; font-size: 0.7rem; opacity: 0.5; }}
        details {{ margin-top: 15px; background: rgba(0,255,255,0.1); border-radius: 12px; padding: 10px; }}
        summary {{ cursor: pointer; font-weight: bold; color: #0ff; }}
        .consideraciones p {{ margin-bottom: 12px; text-align: justify; }}
    </style>
</head>
<body>
<div class="app">
    <div class="sidebar" id="sidebar">
        <div class="sidebar-header">
            <h2><i class="fas fa-dna"></i> AADDNN</h2>
            <p style="font-size:0.75rem;">Arquitectura de Aprendizaje Dinámico Neuronal</p>
        </div>
        <div class="nav-tree" id="navTree"></div>
    </div>
    <button class="sidebar-toggle" id="sidebarToggle"><i class="fas fa-bars"></i> Menú</button>
    <div class="main-content">
        <div class="top-bar">
            <div>
                <h1 id="cursoTitulo">{titulo}</h1>
                <details>
                    <summary><i class="fas fa-university"></i> Información institucional</summary>
                    <div style="margin-top:10px; font-size:0.85rem;">
                        <p><strong>República Bolivariana de Venezuela</strong><br>
                        Ministerio del Poder Popular para la Educación Universitaria<br>
                        Universidad Nacional Experimental de la Gran Caracas (UNEXCA)<br>
                        Núcleo Altagracia · PNF Informática<br>
                        Proyecto Sociotecnológico III · Periodo 2026-1</p>
                        <hr style="margin:10px 0; opacity:0.3;">
                        <p><strong>Tutora:</strong> Ing. Fraynery Céspedes</p>
                        <p><strong>Investigadores:</strong><br>
                        Vanessa Graterol C.I: 28.318.865<br>
                        Adrianny Ramírez C.I: 32.481.439<br>
                        Gerard Sieveres C.I: 10.849.867</p>
                        <p><strong>Marzo de 2026</strong></p>
                    </div>
                </details>
            </div>
            <div class="user-area">
                <input type="text" id="cedula" placeholder="Cédula" class="cedula-input">
                <button id="btnLogin"><i class="fas fa-id-card"></i> Acceder</button>
                <div class="progress-bar-container">
                    <div class="progress-fill" id="progressFill"></div>
                </div>
                <button id="modoBtn" class="modo-toggle"><i class="fas fa-moon"></i></button>
            </div>
        </div>
        <div id="contenidoDinamico">
            <div class="card-tema"><i class="fas fa-info-circle"></i> Selecciona un tema del menú lateral.</div>
        </div>
        <footer>AADDNN · Aprendizaje regenerativo</footer>
    </div>
</div>
<script>
    const estructuraCurso = {json.dumps(estructura, ensure_ascii=False)};
    let usuarioActual = null;
    let currentTemaKey = null;

    function renderNavegacion() {{
        const container = document.getElementById('navTree');
        container.innerHTML = '';
        estructuraCurso.trayectos.forEach((trayecto, tIdx) => {{
            trayecto.semestres.forEach((sem, sIdx) => {{
                const semDiv = document.createElement('div');
                semDiv.className = 'semestre-item';
                const titleSpan = document.createElement('div');
                titleSpan.className = 'semestre-title';
                titleSpan.innerHTML = `<i class="fas fa-layer-group"></i> ${{sem.nombre}} <i class="fas fa-chevron-down" style="font-size:0.7rem;"></i>`;
                const claseList = document.createElement('div');
                claseList.className = 'clase-list';
                sem.clases.forEach((clase, cIdx) => {{
                    const claseDiv = document.createElement('div');
                    claseDiv.className = 'clase-item';
                    claseDiv.setAttribute('data-semestre', sIdx);
                    claseDiv.setAttribute('data-clase', cIdx);
                    
                    // Título del momento (sin número ni paréntesis)
                    const tituloDiv = document.createElement('div');
                    tituloDiv.className = 'clase-titulo';
                    tituloDiv.innerHTML = `<i class="fas fa-book-open"></i> ${{clase.nombre}}`;
                    
                    const sublista = document.createElement('div');
                    sublista.className = 'tema-sublist';
                    (clase.temas || []).forEach((tema, tIdx) => {{
                        const temaSub = document.createElement('div');
                        temaSub.className = 'tema-subitem';
                        temaSub.innerText = tema.nombre;
                        temaSub.onclick = (e) => {{
                            e.stopPropagation();
                            mostrarTema(sIdx, cIdx, tIdx);
                            document.querySelectorAll('.tema-subitem').forEach(el => el.classList.remove('active'));
                            temaSub.classList.add('active');
                            document.querySelectorAll('.clase-item').forEach(el => el.classList.remove('active'));
                            claseDiv.classList.add('active');
                            if(window.innerWidth <= 768) document.getElementById('sidebar').classList.remove('open');
                        }};
                        sublista.appendChild(temaSub);
                    }});
                    claseDiv.appendChild(tituloDiv);
                    claseDiv.appendChild(sublista);
                    tituloDiv.addEventListener('click', (e) => {{
                        e.stopPropagation();
                        sublista.classList.toggle('open');
                        document.querySelectorAll('.clase-item').forEach(el => el.classList.remove('active'));
                        claseDiv.classList.add('active');
                        if(window.innerWidth <= 768) document.getElementById('sidebar').classList.remove('open');
                    }});
                    claseList.appendChild(claseDiv);
                }});
                titleSpan.addEventListener('click', () => {{
                    claseList.classList.toggle('open');
                }});
                semDiv.appendChild(titleSpan);
                semDiv.appendChild(claseList);
                container.appendChild(semDiv);
                if(sIdx === 0) claseList.classList.add('open');
            }});
        }});
    }}

    function mostrarTema(semestreIdx, claseIdx, temaIdx) {{
        const semestre = estructuraCurso.trayectos[0].semestres[semestreIdx];
        if(!semestre) return;
        const clase = semestre.clases[claseIdx];
        if(!clase) return;
        const tema = clase.temas[temaIdx];
        if(!tema) return;
        currentTemaKey = `${{semestreIdx}}_${{claseIdx}}_${{temaIdx}}`;
        const isCompleted = usuarioActual?.progreso?.[currentTemaKey] || false;
        let contenido = tema.consideraciones || 'Sin contenido disponible.';
        const parrafos = contenido.split(/\\n\\s*\\n/);
        let contenidoFormateado = '';
        if (parrafos.length > 1) {{
            contenidoFormateado = parrafos.map(p => `<p>${{p.replace(/\\n/g, '<br>')}}</p>`).join('');
        }} else {{
            contenidoFormateado = contenido.replace(/\\n/g, '<br>');
        }}
        const html = `
            <div class="card-tema">
                <h2><i class="fas fa-chalkboard-user"></i> ${{tema.nombre}}</h2>
                <div class="consideraciones">
                    <i class="fas fa-lightbulb"></i> <strong>Consideraciones:</strong><br>
                    <div style="margin-top: 12px; text-align: justify; line-height: 1.5;">${{contenidoFormateado}}</div>
                </div>
                <div class="completado-check">
                    <input type="checkbox" id="check_${{currentTemaKey}}" ${{isCompleted ? 'checked' : ''}}>
                    <label for="check_${{currentTemaKey}}">Marcar como completado</label>
                </div>
            </div>
        `;
        document.getElementById('contenidoDinamico').innerHTML = html;
        const check = document.getElementById(`check_${{currentTemaKey}}`);
        if(check) {{
            check.addEventListener('change', (e) => {{
                if(usuarioActual) {{
                    if(!usuarioActual.progreso) usuarioActual.progreso = {{}};
                    usuarioActual.progreso[currentTemaKey] = e.target.checked;
                    guardarProgresoLocal();
                    actualizarProgresoGlobal();
                }} else {{
                    alert("Primero ingresa con tu cédula.");
                    e.target.checked = false;
                }}
            }});
        }}
        actualizarProgresoGlobal();
    }}

    function actualizarProgresoGlobal() {{
        if(!usuarioActual || !estructuraCurso) return;
        let total = 0, completados = 0;
        estructuraCurso.trayectos.forEach(t => {{
            t.semestres.forEach((sem, sIdx) => {{
                sem.clases.forEach((clase, cIdx) => {{
                    clase.temas.forEach((_, tIdx) => {{
                        total++;
                        const key = `${{sIdx}}_${{cIdx}}_${{tIdx}}`;
                        if(usuarioActual.progreso?.[key]) completados++;
                    }});
                }});
            }});
        }});
        const percent = total === 0 ? 0 : (completados/total)*100;
        document.getElementById('progressFill').style.width = `${{percent}}%`;
    }}

    function guardarProgresoLocal() {{
        if(usuarioActual) localStorage.setItem(`aaddnn_progreso_${{usuarioActual.cedula}}`, JSON.stringify(usuarioActual.progreso));
    }}

    function cargarProgresoUsuario() {{
        if(!usuarioActual) return;
        const saved = localStorage.getItem(`aaddnn_progreso_${{usuarioActual.cedula}}`);
        usuarioActual.progreso = saved ? JSON.parse(saved) : {{}};
        actualizarProgresoGlobal();
        if(currentTemaKey) {{
            const [s,c,t] = currentTemaKey.split('_').map(Number);
            mostrarTema(s,c,t);
        }}
    }}

    document.getElementById('btnLogin').addEventListener('click', () => {{
        const cedula = document.getElementById('cedula').value.trim();
        if(!cedula) {{ alert("Ingrese cédula"); return; }}
        usuarioActual = {{ cedula, progreso: {{}} }};
        cargarProgresoUsuario();
        alert(`Bienvenido ${{cedula}}`);
        if(!currentTemaKey) {{
            const primerSem = estructuraCurso.trayectos[0]?.semestres[0];
            if(primerSem?.clases.length && primerSem.clases[0].temas.length) {{
                mostrarTema(0,0,0);
                const primerTema = document.querySelector('.tema-subitem');
                if(primerTema) primerTema.classList.add('active');
                const primerClase = document.querySelector('.clase-item');
                if(primerClase) primerClase.classList.add('active');
            }}
        }}
    }});
    document.getElementById('modoBtn').addEventListener('click', () => {{
        document.body.classList.toggle('light');
        const icon = document.getElementById('modoBtn').querySelector('i');
        if(document.body.classList.contains('light')) icon.classList.replace('fa-moon', 'fa-sun');
        else icon.classList.replace('fa-sun', 'fa-moon');
    }});
    document.getElementById('sidebarToggle').addEventListener('click', () => {{
        document.getElementById('sidebar').classList.toggle('open');
    }});
    document.addEventListener('click', (e) => {{
        if(window.innerWidth <= 768 && document.getElementById('sidebar').classList.contains('open')) {{
            if(!document.getElementById('sidebar').contains(e.target) && !document.getElementById('sidebarToggle').contains(e.target))
                document.getElementById('sidebar').classList.remove('open');
        }}
    }});
    renderNavegacion();
    const primerSem = estructuraCurso.trayectos[0]?.semestres[0];
    if(primerSem?.clases.length && primerSem.clases[0].temas.length) {{
        mostrarTema(0,0,0);
        const primerTema = document.querySelector('.tema-subitem');
        if(primerTema) primerTema.classList.add('active');
        const primerClase = document.querySelector('.clase-item');
        if(primerClase) primerClase.classList.add('active');
    }}
</script>
</body>
</html>"""
    ruta_html = destino / "index.html"
    with open(ruta_html, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"✅ index.html guardado en {ruta_html}")

def generar_scripts_auxiliares(destino):
    scripts = {
        "extraer_fragmentos.py": "# Script auxiliar\nprint('Extraer fragmentos')",
        "actualizar_json.py": "# Script auxiliar\nprint('Actualizar JSON')",
        "README.md": "# SGO/PIU\nCurso generado con AADDNN\n\n## Contenido\n- index.html\n- estructura.json"
    }
    for nombre, contenido in scripts.items():
        (destino / nombre).write_text(contenido, encoding="utf-8")
        print(f"✅ {nombre} creado")

def main():
    if len(sys.argv) < 2:
        print("Uso: aaddnn.py <archivo.txt> [carpeta_destino]")
        print("Ejemplo: aaddnn.py curso_limpio.txt .")
        sys.exit(1)
    ruta_doc = sys.argv[1]
    destino = Path(sys.argv[2]) if len(sys.argv) >= 3 else Path(".")
    destino.mkdir(parents=True, exist_ok=True)
    print(f"📄 Procesando: {ruta_doc}")
    texto = convertir_a_txt(ruta_doc)
    estructura = extraer_estructura(texto)
    generar_json(estructura, destino)
    generar_html(destino, estructura)
    generar_scripts_auxiliares(destino)
    print(f"\n🎉 Proyecto generado en {destino.absolute()}")
    print("👉 Abre index.html en tu navegador.")

if __name__ == "__main__":
    main()