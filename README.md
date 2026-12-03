<summary align='center'>
  <h1>🎵 Gerador Musical</h1>
</summary>

<img
  role='presentation'
  src='https://raw.githubusercontent.com/Richard-Passos/readme-kit/9b17b6fa2fb567f76880adbfff92670166776c99/assets/dividers/cyber_bottom.svg'
/>

<br>
<br>

<summary>
  <h2>👀 Sobre o Projeto</h2>
</summary>

<p>
  Projeto desenvolvido para a disciplina de Desenvolvimento de Software da UFRGS. O sistema transforma textos em sequências musicais, interpretando seus caracteres para gerar notas, pausas e mudanças nos parâmetros de execução.
</p>

<p>
  Desenvolvido em Python, com PyGame para a interface gráfica e reprodução MIDI e FluidSynth opcional para síntese em tempo real via SoundFont, o projeto utiliza orientação a objetos e o padrão MVC para organizar suas responsabilidades e facilitar a evolução do código.
</p>

<img
  role='presentation'
  src='https://raw.githubusercontent.com/Richard-Passos/readme-kit/9b17b6fa2fb567f76880adbfff92670166776c99/assets/dividers/cyber_badge.svg'
/>

<summary>
  <h2>🎬 Demo</h2>
</summary>

<p>
  Em breve! A demonstração interativa ainda está em desenvolvimento.
</p>

<img
  src="./public/404.jpg"
  alt="Ilustração indicando conteúdo em construção"
/>

<img
  role='presentation'
  src='https://raw.githubusercontent.com/Richard-Passos/readme-kit/9b17b6fa2fb567f76880adbfff92670166776c99/assets/dividers/cyber_badge.svg'
/>

<summary>
  <h2>📂 Estrutura do Projeto</h2>
</summary>

```text
src/
├── bootstrap.py # Composição MVC, ponte View/Controllers e persistência de sessão
├── controller/  # Coordenação das ações e do fluxo da aplicação
├── view/        # Contratos de interface e implementação Pygame (view/pygame/)
├── model/       # Dados, regras musicais, geração MIDI e reprodução de áudio
└── utils/       # Recursos auxiliares (erros e tipos compartilhados)
```

<img
  role='presentation'
  src='https://raw.githubusercontent.com/Richard-Passos/readme-kit/9b17b6fa2fb567f76880adbfff92670166776c99/assets/dividers/cyber_badge.svg'
/>

<summary>
  <h2>▶️ Execução, Sintaxe e FluidSynth</h2>
</summary>

<p>
  Para executar a interface gráfica integrada aos controllers MVC, defina <code>PYTHONPATH=src</code> e inicie <code>bootstrap</code>. A sessão do editor é salva automaticamente em <code>dados/session.txt</code> ao fechar e restaurada ao reabrir.
</p>

<pre>
$env:PYTHONPATH = "src"
python -m bootstrap
</pre>

<p>
  Sem SoundFont configurada, a reprodução utiliza automaticamente o caminho <b>MIDI/PyGame</b>. Para usar síntese <b>FluidSynth</b> com SoundFont <code>.sf2</code>, configure opcionalmente as variáveis de ambiente abaixo (ou mantenha <code>GeneralUser-GS/GeneralUser-GS.sf2</code> e os binários nativos na pasta da aplicação):
</p>

<ul>
  <li><code>SOUNDFONT_PATH</code>: caminho para o arquivo <code>.sf2</code> (ex.: <code>GeneralUser-GS.sf2</code>).</li>
  <li><code>FLUIDSYNTH_LIB_DIR</code>: diretório contendo a biblioteca nativa FluidSynth (no Windows, onde estão <code>libfluidsynth-3.dll</code> e dependências).</li>
  <li><code>FLUIDSYNTH_DRIVER</code>: driver de áudio desejado (no Windows, o padrão é <code>dsound</code>).</li>
</ul>

<p>
  <b>Sintaxe musical (compasso 4/4):</b> cada linha do editor representa uma voz (até 4 linhas/vozes). As figuras de duração seguem os valores musicais de <code>:1</code> a <code>:7</code>, com pausas explícitas em <code>[N]</code>:
</p>

<ul>
  <li><code>:1</code> Semibreve (4 batidas), <code>:2</code> Mínima (2 batidas), <code>:3</code> Semínima (1 batida), <code>:4</code> Colcheia (0,5 batida), <code>:5</code> Semicolcheia (0,25 batida), <code>:6</code> Fusa (0,125 batida), <code>:7</code> Semifusa (0,0625 batida).</li>
  <li>Notas e acidentes: <code>C</code>–<code>B</code> com opcionais <code>b</code> ou <code>#</code> (ex.: <code>C:3</code>, <code>F#:4</code>, <code>Bb:2</code>).</li>
  <li>Pausa: <code>[N]</code> (ex.: <code>[1]</code> para pausa de 1 batida). Controles inline: <code>&gt;</code>/<code>&lt;</code> (BPM), <code>?</code>/<code>V</code> (oitava), espaço (dobra o volume), <code>!</code>/<code>,</code>/<code>;</code>/dígitos (instrumento).</li>
</ul>

<p>
  Também é possível usar <code>MusicTimelineFluidSynthPlayback</code> diretamente a partir do Model:
</p>

<pre>
from pathlib import Path
from model.playback import MusicTimelineFluidSynthPlayback

soundfont_path = Path("caminho/para/GeneralUser-GS.sf2")
playback = MusicTimelineFluidSynthPlayback(music_timeline, soundfont_path)
thread = playback.play()
playback.pause()
playback.resume()
playback.stop()
playback.close()
</pre>

<img
  role='presentation'
  src='https://raw.githubusercontent.com/Richard-Passos/readme-kit/9b17b6fa2fb567f76880adbfff92670166776c99/assets/dividers/cyber_badge.svg'
/>

<summary>
  <h2>🧪 Testes, Tipagem e Empacotamento</h2>
</summary>

<pre>
# Suíte completa de testes unitários e de integração
python -m unittest discover -s src -p "*test.py" -t src

# Verificação estática de tipos em todo o projeto
python -m mypy src

# Gerar executável Windows com PyInstaller
pyinstaller --onefile --windowed --name GeradorMusical --paths src --add-data "src/view/pygame/Static_Background.png;view/pygame" --hidden-import fluidsynth --distpath . --workpath build --specpath build src/bootstrap.py
</pre>

<img
  role='presentation'
  src='https://raw.githubusercontent.com/Richard-Passos/readme-kit/9b17b6fa2fb567f76880adbfff92670166776c99/assets/dividers/cyber_badge.svg'
/>

<summary>
  <h2>🛠️ Tecnologias</h2>
</summary>

<ul>
  <li><b>Python:</b> linguagem utilizada no desenvolvimento.</li>
  <li><b>PyGame:</b> interface gráfica, reprodução e controle do áudio MIDI.</li>
  <li><b>FluidSynth:</b> síntese MIDI em tempo real com SoundFont externa.</li>
  <li><b>MyPy:</b> tipagem estática.</li>
  <li><b>Unittest:</b> testes unitários e de integração.</li>
  <li><b>Git e GitHub:</b> versionamento e colaboração.</li>
</ul>

<img
  role='presentation'
  src='https://raw.githubusercontent.com/Richard-Passos/readme-kit/9b17b6fa2fb567f76880adbfff92670166776c99/assets/dividers/cyber_badge.svg'
/>

<summary>
  <h2>🎯 Objetivo</h2>
</summary>

<p>
  O foco do projeto é desenvolver um software organizado, testável e fácil de manter. A arquitetura deve permitir incorporar novas regras e funcionalidades conforme os requisitos evoluem, evitando alterações desnecessárias em partes já existentes.
</p>

<p>
  Para isso, buscamos aplicar boas práticas de programação, princípios SOLID e refatoração contínua ao longo do desenvolvimento.
</p>
