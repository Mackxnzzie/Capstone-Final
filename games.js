/* ── MindCare Games Engine v3 ─────────────────────────────── */
/* Fixed: 90s timer, proper score tracking, auto-end on timeout */

const GAME_TIME = 90; // seconds
let currentGame = null;
let gameStartTime = null;
let timerInterval = null;
let timeLeft = GAME_TIME;
let currentScore = 0;
let maxScoreVal = 0;
let gameOver = false;

// ── Utilities ────────────────────────────────────────────────
const shuffle = a => { const b=[...a]; for(let i=b.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[b[i],b[j]]=[b[j],b[i]]} return b; };

function updScore(s,m) {
  currentScore=s; maxScoreVal=m;
  document.getElementById('curScore').textContent=s;
  document.getElementById('maxScore').textContent=m;
}

function startTimer() {
  timeLeft = GAME_TIME;
  gameStartTime = Date.now();
  const arc = document.getElementById('timerArc');
  const num = document.getElementById('timerNum');
  const circumference = 2 * Math.PI * 30; // 188.5

  timerInterval = setInterval(() => {
    timeLeft--;
    const offset = circumference * (1 - timeLeft / GAME_TIME);
    arc.style.strokeDashoffset = offset;
    num.textContent = timeLeft;

    if (timeLeft <= 20) {
      arc.style.stroke = '#dc2626';
      num.style.color = '#dc2626';
    } else if (timeLeft <= 45) {
      arc.style.stroke = '#d97706';
      num.style.color = '#d97706';
    }

    if (timeLeft <= 0) {
      clearInterval(timerInterval);
      if (!gameOver) endGame(true);
    }
  }, 1000);
}

function stopTimer() {
  clearInterval(timerInterval);
  return GAME_TIME - timeLeft;
}

function endGame(timedOut = false) {
  if (gameOver) return;
  gameOver = true;
  stopTimer();
  const duration = GAME_TIME - timeLeft;
  saveScore(currentGame, currentScore, maxScoreVal, duration, timedOut);
  showResult(currentScore, maxScoreVal, duration, timedOut);
}

function loadGame(type) {
  currentGame = type; gameOver = false;
  currentScore = 0; maxScoreVal = 0;
  document.getElementById('gameSelector').classList.add('hidden');
  document.getElementById('gameArena').classList.remove('hidden');
  document.getElementById('resultModal').classList.add('hidden');

  // Reset timer ring
  const arc = document.getElementById('timerArc');
  arc.style.strokeDashoffset = '0';
  arc.style.stroke = 'var(--accent)';
  document.getElementById('timerNum').style.color = 'var(--t1)';
  document.getElementById('timerNum').textContent = GAME_TIME;

  const titles = {'card-match':'🃏 Card Matching','word-recall':'📖 Word Recall','number-sequence':'🔢 Number Sequence','pattern-recognition':'🔷 Pattern Recognition'};
  document.getElementById('gameTitle').textContent = titles[type];
  document.getElementById('gameContent').innerHTML = '';

  updScore(0, 0);
  startTimer();

  if (type === 'card-match') initCardMatch();
  else if (type === 'word-recall') initWordRecall();
  else if (type === 'number-sequence') initNumberSequence();
  else if (type === 'pattern-recognition') initPatternRecognition();
}

function exitGame() {
  clearInterval(timerInterval); gameOver = true;
  document.getElementById('gameArena').classList.add('hidden');
  document.getElementById('resultModal').classList.add('hidden');
  document.getElementById('gameSelector').classList.remove('hidden');
  currentGame = null;
}

function playAgain() {
  if (currentGame) loadGame(currentGame);
}

function saveScore(gameType, score, max, duration, timedOut) {
  fetch('/save_score', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify({game_type:gameType, score, max_score:max, duration, timed_out:timedOut})
  }).catch(console.error);
}

function getMedicalFeedback(pct, gameType) {
  const gameNames = {'card-match':'Visual Memory','word-recall':'Verbal Memory','number-sequence':'Working Memory','pattern-recognition':'Pattern Recognition'};
  const name = gameNames[gameType] || gameType;
  if (pct >= 80) return `<strong>🟢 ${name}:</strong> Excellent performance. This domain appears well-preserved. Continue regular practice to maintain this level.`;
  if (pct >= 60) return `<strong>🟡 ${name}:</strong> Good performance with some room for improvement. Regular daily exercises are recommended.`;
  if (pct >= 40) return `<strong>🟠 ${name}:</strong> Moderate performance. This domain may benefit from targeted exercises. Consider discussing with your caregiver.`;
  return `<strong>🔴 ${name}:</strong> This domain shows difficulty. Your caregiver should be informed for clinical assessment.`;
}

function showResult(score, max, duration, timedOut) {
  const pct = max > 0 ? Math.round(score / max * 100) : 0;
  const emoji = pct >= 80 ? '🎉' : pct >= 60 ? '👍' : pct >= 40 ? '💪' : '🤍';
  const title = pct >= 80 ? 'Excellent Work!' : pct >= 60 ? 'Good Effort!' : pct >= 40 ? 'Keep Practicing!' : 'You Tried Your Best!';

  document.getElementById('resEmoji').textContent = emoji;
  document.getElementById('resTitle').textContent = title;
  document.getElementById('resPct').textContent = pct + '%';
  document.getElementById('resDet').innerHTML =
    `Score: <strong>${score} / ${max}</strong> &nbsp;·&nbsp; Time: <strong>${duration}s</strong>` +
    (timedOut ? ' &nbsp;·&nbsp; <span style="color:var(--orange)">Time ran out</span>' : '');
  document.getElementById('resMedical').innerHTML = getMedicalFeedback(pct, currentGame);

  const ring = document.getElementById('resRing');
  const pctEl = document.getElementById('resPct');
  if (pct >= 70) { ring.style.borderColor='var(--green)'; ring.style.background='var(--green-bg)'; pctEl.style.color='var(--green)'; }
  else if (pct >= 40) { ring.style.borderColor='var(--yellow)'; ring.style.background='var(--yellow-bg)'; pctEl.style.color='var(--yellow)'; }
  else { ring.style.borderColor='var(--red)'; ring.style.background='var(--red-bg)'; pctEl.style.color='var(--red)'; }

  document.getElementById('resultModal').classList.remove('hidden');
}

// ══════════════════════════════════════════════════════════════
// GAME 1: CARD MATCHING
// ══════════════════════════════════════════════════════════════
function initCardMatch() {
  const emojis = ['🍎','🐘','🌺','🎸','🦋','🍕','🚀','🌙'];
  const cards = shuffle([...emojis,...emojis]);
  updScore(0, emojis.length);

  document.getElementById('gameContent').innerHTML = `
    <div class="game-instr"><span>💡</span> Find all ${emojis.length} matching pairs before time runs out!</div>
    <div class="cards-grid" id="cardsGrid"></div>`;

  const grid = document.getElementById('cardsGrid');
  let flipped=[], locked=false, matched=0;

  cards.forEach((emoji,i)=>{
    const card = document.createElement('div');
    card.className='flip-card'; card.dataset.value=emoji;
    card.innerHTML=`<div class="flip-inner"><div class="flip-front">🧠</div><div class="flip-back">${emoji}</div></div>`;
    card.addEventListener('click',()=>{
      if(locked||card.classList.contains('flipped')||card.classList.contains('matched')||gameOver)return;
      card.classList.add('flipped'); flipped.push(card);
      if(flipped.length===2){
        locked=true;
        setTimeout(()=>{
          const[a,b]=flipped;
          if(a.dataset.value===b.dataset.value){
            a.classList.add('matched'); b.classList.add('matched');
            matched++; updScore(matched, emojis.length);
            if(matched===emojis.length && !gameOver) endGame(false);
          } else {
            a.classList.remove('flipped'); b.classList.remove('flipped');
          }
          flipped=[]; locked=false;
        },850);
      }
    });
    grid.appendChild(card);
  });
}

// ══════════════════════════════════════════════════════════════
// GAME 2: WORD RECALL
// ══════════════════════════════════════════════════════════════
function initWordRecall() {
  const wordSets=[
    ['Apple','River','Mountain','Clock','Garden','Window'],
    ['Doctor','Flower','Market','Pillow','Thunder','Bridge'],
    ['Butter','Canyon','Lantern','Parrot','Marble','Trumpet'],
  ];
  const words = wordSets[Math.floor(Math.random()*wordSets.length)];
  updScore(0, words.length);

  document.getElementById('gameContent').innerHTML = `
    <div class="word-stage">
      <div class="game-instr" id="wInstr"><span>👁️</span> Memorise these ${words.length} words. Then recall them!</div>
      <div class="words-display" id="wDisplay">
        ${words.map((w,i)=>`<span class="word-chip" style="animation-delay:${i*0.1}s">${w}</span>`).join('')}
      </div>
      <div id="wCountdown" style="text-align:center;font-size:52px;font-weight:800;color:var(--accent);min-height:64px"></div>
      <div id="wRecall" class="hidden">
        <div class="recall-row">
          <input type="text" class="input recall-input" id="wInput" placeholder="Type a word you remember…" autocomplete="off">
          <button class="btn btn-primary" onclick="submitWord()">Submit</button>
        </div>
        <div class="recalled-chips" id="wChips"></div>
      </div>
      <div class="prog-row hidden" id="wProg">
        <span class="prog-label" id="wProgLabel">0 / ${words.length} recalled</span>
        <div class="prog-track"><div class="prog-fill" id="wProgFill" style="width:0%"></div></div>
      </div>
    </div>`;

  window._wWords = words.map(w=>w.toLowerCase());
  window._wCorrect = new Set();
  window._wSubmitted = new Set();

  // 10s memorise countdown
  let count = 10;
  const cdEl = document.getElementById('wCountdown');
  cdEl.textContent = count;
  const cd = setInterval(()=>{
    count--;
    cdEl.textContent = count > 0 ? count : '';
    if(count<=0){
      clearInterval(cd);
      document.getElementById('wDisplay').innerHTML='<span style="color:var(--t4);font-style:italic">Words hidden — recall them now!</span>';
      document.getElementById('wRecall').classList.remove('hidden');
      document.getElementById('wProg').classList.remove('hidden');
      document.getElementById('wInstr').innerHTML='<span>🧠</span> Type each word you remember and press Submit!';
      const inp=document.getElementById('wInput'); if(inp)inp.focus();
      inp.addEventListener('keydown',e=>{if(e.key==='Enter')submitWord()});
    }
  },1000);
}

function submitWord() {
  if(gameOver)return;
  const inp = document.getElementById('wInput');
  const word = inp.value.trim().toLowerCase(); if(!word)return;
  inp.value='';
  const all=window._wWords||[], subm=window._wSubmitted||new Set(), corr=window._wCorrect||new Set();
  if(subm.has(word))return;
  subm.add(word);
  const ok = all.includes(word) && !corr.has(word);
  if(ok){ corr.add(word); currentScore++; updScore(currentScore, maxScoreVal); }
  const chip=document.createElement('span');
  chip.className=`rchip ${ok?'ok':'no'}`;
  chip.textContent=word.charAt(0).toUpperCase()+word.slice(1);
  document.getElementById('wChips').appendChild(chip);
  const pct=all.length>0?(corr.size/all.length*100):0;
  document.getElementById('wProgFill').style.width=pct+'%';
  document.getElementById('wProgLabel').textContent=`${corr.size} / ${all.length} recalled`;
  if(corr.size===all.length && !gameOver) endGame(false);
}

// ══════════════════════════════════════════════════════════════
// GAME 3: NUMBER SEQUENCE
// ══════════════════════════════════════════════════════════════
function initNumberSequence() {
  const ROUNDS = 5;
  updScore(0, ROUNDS);
  window._nsRound=0; window._nsCorrect=0; window._nsTotal=ROUNDS; window._nsSeq=[];

  document.getElementById('gameContent').innerHTML=`
    <div class="number-stage">
      <div class="game-instr"><span>👁️</span> Watch the numbers, then type them back in order.</div>
      <div class="prog-row">
        <span class="prog-label" id="nsProg">Round 1 / ${ROUNDS}</span>
        <div class="prog-track"><div class="prog-fill" id="nsFill" style="width:0%"></div></div>
      </div>
      <div class="number-display" id="numDisp"><span style="color:var(--t4);font-style:italic;font-size:14px">Get ready…</span></div>
      <div id="nsInput" class="hidden" style="display:flex;gap:10px;margin-top:16px">
        <input type="text" class="input" id="nsIn" placeholder="Type the numbers separated by spaces…" autocomplete="off">
        <button class="btn btn-primary" onclick="submitSeq()">Check</button>
      </div>
      <div id="nsFeedback" style="margin-top:12px;font-size:14.5px;min-height:22px"></div>
    </div>`;

  document.getElementById('nsIn') && document.getElementById('nsIn').addEventListener('keydown',e=>{if(e.key==='Enter')submitSeq()});
  showNextSeq();
}

function showNextSeq(){
  if(gameOver)return;
  const round=window._nsRound, total=window._nsTotal;
  if(round>=total){endGame(false);return}
  window._nsRound=round+1;
  const len=3+Math.floor(round/2);
  const seq=Array.from({length:len},()=>Math.floor(Math.random()*9)+1);
  window._nsSeq=seq;
  document.getElementById('nsProg').textContent=`Round ${round+1} / ${total}`;
  document.getElementById('nsFill').style.width=((round/total)*100)+'%';
  document.getElementById('nsInput').classList.add('hidden');
  document.getElementById('nsFeedback').textContent='';
  const disp=document.getElementById('numDisp');
  disp.innerHTML='';
  let i=0;
  const show=()=>{
    if(gameOver)return;
    if(i===0)disp.innerHTML='';
    if(i<seq.length){
      const b=document.createElement('div'); b.className='num-bubble'; b.textContent=seq[i];
      disp.appendChild(b); i++; setTimeout(show,750);
    } else {
      setTimeout(()=>{
        if(gameOver)return;
        disp.innerHTML='<span style="color:var(--t4);font-style:italic;font-size:14px">Type the sequence!</span>';
        document.getElementById('nsInput').classList.remove('hidden');
        const inp=document.getElementById('nsIn'); if(inp){inp.value='';inp.focus()}
      },400);
    }
  };
  show();
}

function submitSeq(){
  if(gameOver)return;
  const inp=document.getElementById('nsIn');
  const user=inp.value.trim().split(/[\s,]+/).map(Number).filter(n=>!isNaN(n));
  const correct=window._nsSeq;
  const ok=user.length===correct.length&&user.every((n,i)=>n===correct[i]);
  if(ok){window._nsCorrect++;currentScore++;updScore(currentScore,maxScoreVal);document.getElementById('nsFeedback').innerHTML='<span style="color:var(--green);font-weight:700">✓ Correct! Great job.</span>'}
  else{document.getElementById('nsFeedback').innerHTML=`<span style="color:var(--red)">✗ It was: <strong>${correct.join(' – ')}</strong></span>`}
  setTimeout(showNextSeq,1500);
}

// ══════════════════════════════════════════════════════════════
// GAME 4: PATTERN RECOGNITION
// ══════════════════════════════════════════════════════════════
function initPatternRecognition() {
  const allPatterns=[
    {seq:['🔴','🔵','🔴','🔵','🔴'],ans:'🔵',opts:['🔵','🟢','🟡','🔴']},
    {seq:['🟠','🟡','🟢','🔵','🟠','🟡','🟢'],ans:'🔵',opts:['🔴','🔵','🟣','🟡']},
    {seq:['⭐','⭐','🌙','⭐','⭐','🌙'],ans:'⭐',opts:['🌙','☀️','⭐','💫']},
    {seq:['🐶','🐱','🐶','🐱','🐶'],ans:'🐱',opts:['🐱','🐭','🐰','🐸']},
    {seq:['🍎','🍊','🍋','🍎','🍊'],ans:'🍋',opts:['🍎','🍊','🍋','🍇']},
    {seq:['🔺','🔻','🔺','🔻','🔺'],ans:'🔻',opts:['🔺','🔻','🔷','🔸']},
    {seq:['🌸','🌼','🌸','🌼','🌸'],ans:'🌼',opts:['🌸','🌼','🌻','🌺']},
    {seq:['🐠','🐙','🐠','🐙','🐠'],ans:'🐙',opts:['🐠','🦈','🐙','🐋']},
  ];
  const selected=shuffle(allPatterns).slice(0,6);
  updScore(0, selected.length);
  window._prPatterns=selected; window._prIdx=0;

  document.getElementById('gameContent').innerHTML=`
    <div class="pattern-stage">
      <div class="game-instr"><span>🔍</span> What comes next in the pattern?</div>
      <div class="prog-row">
        <span class="prog-label" id="prProg">Question 1 / ${selected.length}</span>
        <div class="prog-track"><div class="prog-fill" id="prFill" style="width:0%"></div></div>
      </div>
      <div id="prContent"></div>
    </div>`;
  renderPattern();
}

function renderPattern(){
  if(gameOver)return;
  const patterns=window._prPatterns, idx=window._prIdx;
  if(idx>=patterns.length){endGame(false);return}
  const p=patterns[idx];
  document.getElementById('prProg').textContent=`Question ${idx+1} / ${patterns.length}`;
  document.getElementById('prFill').style.width=((idx/patterns.length)*100)+'%';
  document.getElementById('prContent').innerHTML=`
    <div style="margin-bottom:13px;font-size:14px;color:var(--t3)">Choose the next item:</div>
    <div class="pattern-display">
      ${p.seq.map(s=>`<span>${s}</span>`).join('<span class="pattern-sep">→</span>')}
      <span class="pattern-sep">→</span>
      <span style="font-size:28px;color:var(--t4)">?</span>
    </div>
    <div class="pattern-opts" id="patOpts">
      ${shuffle(p.opts).map(opt=>`<button class="pat-opt" onclick="selectPat('${opt}','${p.ans}')">${opt}</button>`).join('')}
    </div>`;
}

function selectPat(chosen,answer){
  if(gameOver)return;
  document.querySelectorAll('.pat-opt').forEach(b=>{
    b.onclick=null;
    if(b.textContent===answer)b.classList.add('ok');
    if(b.textContent===chosen&&chosen!==answer)b.classList.add('no');
  });
  if(chosen===answer){currentScore++;updScore(currentScore,maxScoreVal)}
  window._prIdx++;
  setTimeout(renderPattern,950);
}