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
  Desenvolvido em Python, com PyGame para a reprodução sonora, o projeto utiliza orientação a objetos e o padrão MVC para organizar suas responsabilidades e facilitar a evolução do código.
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
├── controller/  # Coordenação das ações e do fluxo da aplicação
├── view/        # Interface gráfica e interação com o usuário
├── model/       # Dados, regras musicais e lógica do domínio
└── utlls/       # Recursos auxliadores
```

<img
  role='presentation'
  src='https://raw.githubusercontent.com/Richard-Passos/readme-kit/9b17b6fa2fb567f76880adbfff92670166776c99/assets/dividers/cyber_badge.svg'
/>

<summary>
  <h2>🔊 Reprodução direta com FluidSynth</h2>
</summary>

<p>
  Além da reprodução de arquivos MIDI com PyGame, o modelo pode enviar eventos da linha do tempo diretamente ao FluidSynth. O pacote Python pyFluidSynth é instalado como dependência do projeto; a biblioteca nativa FluidSynth e um arquivo SoundFont (.sf2) devem ser instalados/configurados separadamente.
</p>

<p>
  Crie <code>MusicTimelineFluidSynthPlayback</code> com a linha do tempo e o caminho do SoundFont. No Windows, informe também <code>native_library_directory</code> se a biblioteca nativa não estiver no caminho de busca padrão do sistema.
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

<p>
  Para integrar esse player aos controllers, configure <code>PlaybackController</code> com <code>music_creator</code> e passe <code>playback_controller.load_music</code> como <code>on_timeline_generated</code> de <code>MusicGeneratorController</code>. A reprodução de arquivos MIDI continua usando seu próprio criador; a conexão com uma View concreta ainda precisa ser feita pela aplicação.
</p>

<img
  role='presentation'
  src='https://raw.githubusercontent.com/Richard-Passos/readme-kit/9b17b6fa2fb567f76880adbfff92670166776c99/assets/dividers/cyber_badge.svg'
/>

<summary>
  <h2>🛠️ Tecnologias</h2>
</summary>

<ul>
  <li><b>Python:</b> linguagem utilizada no desenvolvimento.</li>
  <li><b>PyGame:</b> reprodução e controle do áudio.</li>
  <li><b>FluidSynth:</b> síntese MIDI em tempo real com SoundFont externo.</li>
  <li><b>MyPy:</b> tipagem estática.</li>
  <li><b>Unittest:</b> testes unitários.</li>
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
