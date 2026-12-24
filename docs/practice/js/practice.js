/* ==========================================================================
   每日练习模块
   L4：五度圈 + 练习工作区（和弦 | 进行 | 织体）
   - 和弦：构成音 + 薄/厚手型
   - 进行：固定四分柱式，只练连接与按拍指法
   - 织体：同一条进行换弹法，打开 MusicXML
   ========================================================================== */

(async function init() {
  renderNav('practice');
  renderFooter();

  const root = document.getElementById('app');
  const [practice, chordsData, progData, textureData] = await Promise.all([
    fetchJSON('practice.json'),
    fetchJSON('chords.json'),
    fetchJSON('progressions.json'),
    fetchJSON('textures.json'),
  ]);

  if (!practice || !chordsData) {
    root.innerHTML = renderState('练习数据加载失败，请稍后重试');
    return;
  }

  const progressions = progressionCatalog(progData);

  let dayIndex = 0;
  let practiceIndex = 0;
  let practiceMode = 'chord';
  let progressionId = progressions[0] ? progressions[0].id : '1645';
  let texturePatternId = 'T2';
  let textureLayer = 'basic';
  let drillTonic = 'C';

  const CIRCLE_MAJOR = ['C', 'G', 'D', 'A', 'E', 'B', 'F#', 'Db', 'Ab', 'Eb', 'Bb', 'F'];
  const CIRCLE_MINOR = ['Am', 'Em', 'Bm', 'F#m', 'C#m', 'G#m', 'Ebm', 'Bbm', 'Fm', 'Cm', 'Gm', 'Dm'];
  const RELATIVE_MINOR = {
    C: 'Am', G: 'Em', D: 'Bm', A: 'F#m', E: 'C#m', B: 'G#m',
    'F#': 'Ebm', Db: 'Bbm', Ab: 'Fm', Eb: 'Cm', Bb: 'Gm', F: 'Dm',
  };

  const GREEN = {
    outIdle: '#F4F4F5',
    inIdle: '#FAFAFA',
    outActive: '#047857',
    inActive: '#059669',
    center: '#10B981',
    on: '#FFFFFF',
    strokeIdle: '#E5E5E5',
    strokeActive: '#065F46',
    labelMuted: '#737373',
  };

  const tonicsOf = group => (group.tonics === 'all' ? chordsData.tonics : group.tonics);

  function activeMajors(group) {
    return tonicsOf(group);
  }

  function activeMinors(group) {
    return activeMajors(group).map(t => RELATIVE_MINOR[t]).filter(Boolean);
  }

  function drillTonicsForDay(group) {
    return tonicsOf(group);
  }

  function defaultDrillTonic(group) {
    const dayTonics = drillTonicsForDay(group);
    return dayTonics[0] || 'C';
  }

  function polar(cx, cy, r, deg) {
    const rad = (deg - 90) * Math.PI / 180;
    return [cx + r * Math.cos(rad), cy + r * Math.sin(rad)];
  }

  function ringWedge(cx, cy, rOuter, rInner, i) {
    const start = i * 30 - 15;
    const end = start + 30;
    const [x1, y1] = polar(cx, cy, rOuter, start);
    const [x2, y2] = polar(cx, cy, rOuter, end);
    const [x3, y3] = polar(cx, cy, rInner, end);
    const [x4, y4] = polar(cx, cy, rInner, start);
    return `M${x1.toFixed(2)} ${y1.toFixed(2)} A${rOuter} ${rOuter} 0 0 1 ${x2.toFixed(2)} ${y2.toFixed(2)} L${x3.toFixed(2)} ${y3.toFixed(2)} A${rInner} ${rInner} 0 0 0 ${x4.toFixed(2)} ${y4.toFixed(2)} Z`;
  }

  function labelAt(cx, cy, r, i, text, fill, size) {
    const mid = i * 30;
    const [x, y] = polar(cx, cy, r, mid);
    return `<text x="${x.toFixed(2)}" y="${y.toFixed(2)}" text-anchor="middle" dominant-baseline="central"
      font-size="${size}" font-weight="600" fill="${fill}" font-family="inherit">${escapeHtml(text)}</text>`;
  }

  function renderCircle(group) {
    const majors = new Set(activeMajors(group));
    const minors = new Set(activeMinors(group));
    const cx = 200;
    const cy = 200;
    const rOut = 188;
    const rMid = 128;
    const rIn = 72;

    const outer = CIRCLE_MAJOR.map((name, i) => {
      const on = majors.has(name);
      return `<path d="${ringWedge(cx, cy, rOut, rMid, i)}"
        fill="${on ? GREEN.outActive : GREEN.outIdle}"
        stroke="${on ? GREEN.strokeActive : '#FFFFFF'}" stroke-width="2"/>`;
    }).join('');

    const inner = CIRCLE_MINOR.map((name, i) => {
      const on = minors.has(name);
      return `<path d="${ringWedge(cx, cy, rMid, rIn, i)}"
        fill="${on ? GREEN.inActive : GREEN.inIdle}"
        stroke="${on ? GREEN.strokeActive : '#FFFFFF'}" stroke-width="2"/>`;
    }).join('');

    const majorLabels = CIRCLE_MAJOR.map((name, i) =>
      labelAt(cx, cy, (rOut + rMid) / 2, i, name, majors.has(name) ? GREEN.on : GREEN.labelMuted, 15)
    ).join('');

    const minorLabels = CIRCLE_MINOR.map((name, i) =>
      labelAt(cx, cy, (rMid + rIn) / 2, i, name, minors.has(name) ? GREEN.on : '#A1A1AA', 12)
    ).join('');

    const dayLabel = escapeHtml(group.day);
    return `
      <svg class="fifths-svg" viewBox="0 0 400 400" role="img" aria-label="五度圈：${dayLabel} 当日调组">
        ${outer}
        ${inner}
        <circle cx="${cx}" cy="${cy}" r="${rIn - 2}" fill="${GREEN.center}"/>
        <text x="${cx}" y="${cy - 8}" text-anchor="middle" fill="${GREEN.on}" font-size="13" font-weight="700">${dayLabel}</text>
        <text x="${cx}" y="${cy + 12}" text-anchor="middle" fill="${GREEN.on}" font-size="12" font-weight="500">当日调组</text>
        ${majorLabels}
        ${minorLabels}
      </svg>
    `;
  }

  function renderTonicSwitch(dayTonics) {
    return dayTonics.map(t => `
      <button type="button" class="${t === drillTonic ? 'active' : ''}" data-drill-tonic="${escapeHtml(t)}">${escapeHtml(t)}</button>
    `).join('');
  }

  function renderModeTabs() {
    const modes = [
      ['chord', '和弦练习'],
      ['progression', '进行练习'],
      ['texture', '织体练习'],
    ];
    return `
      <div class="practice-mode-tabs">
        ${modes.map(([id, label]) => `
          <button type="button" class="${practiceMode === id ? 'active' : ''}" data-practice-mode="${id}">${label}</button>
        `).join('')}
      </div>
    `;
  }

  function renderWorkspaceShell(bodyHtml, dayTonics) {
    return `
      <section class="section">
        <div class="practice-workspace">
          <div class="practice-bar">
            ${renderModeTabs()}
            <div class="tonic-switch" aria-label="当日练习调">
              ${renderTonicSwitch(dayTonics)}
            </div>
          </div>
          ${bodyHtml}
        </div>
      </section>
    `;
  }

  function renderProgressionWorkspace(dayTonics) {
    const prog = progressions.find(p => p.id === progressionId) || progressions[0];
    if (!prog) {
      return renderWorkspaceShell('<p class="note">进行练习数据待补充。</p>', dayTonics);
    }
    const combo = featuredCombo(prog);
    const body = `
      <p class="note" style="margin:0 0 8px">侧重点：和弦怎么接。全程用四分柱式，先求走完不停。</p>
      <p class="note practice-pass">过关：一条进行能连贯走两遍，换和弦时右手尽量少移动。</p>
      ${renderFilterPanel('进行', renderProgressionChips())}
      ${renderPracticeKit(prog, combo, chordsData, {
        tonicLabel: `${drillTonic} 大调`,
        practiceKey: drillTonic,
        showRhythm: false,
      })}
      <div class="chips" style="margin-top:16px">
        <a class="chip" href="../progressions/detail.html#id=${encodeURIComponent(prog.id)}">查看 ${escapeHtml(prog.code)} 进行详情</a>
      </div>
    `;
    return renderWorkspaceShell(body, dayTonics);
  }

  function renderChordWorkspace(dayTonics) {
    const current = practice.practices[practiceIndex];
    const chord = findChord(chordsData.chords, current.chordId);
    const linkedProg = (current.progressionId && progressions.find(p => p.id === current.progressionId)) || null;

    const typeChips = practice.practices.map((p, i) => {
      const c = findChord(chordsData.chords, p.chordId);
      const label = c ? c.typeName.replace(/和弦$/, '') : p.chordId;
      return `<button type="button" class="${i === practiceIndex ? 'active' : ''}" data-practice="${i}">${escapeHtml(label)}</button>`;
    }).join('');

    const body = `
      <p class="note" style="margin:0 0 8px">侧重点：这一个和弦是什么，手怎么放。不接下一个和弦，也不换节奏。</p>
      <p class="note practice-pass">过关：不看图，也能在当日调里摆出薄、厚两种按法。大七另有「中」。</p>
      <div class="practice-filters">${typeChips}</div>
      ${renderChordPracticePanel(chord, drillTonic, chordsData, linkedProg)}
    `;
    return renderWorkspaceShell(body, dayTonics);
  }

  function renderProgressionChips() {
    return progressions.map(p => `
      <button type="button" class="${p.id === progressionId ? 'active' : ''}" data-progression-id="${escapeHtml(p.id)}">
        ${escapeHtml(p.code)}
      </button>
    `).join('');
  }

  function renderFilterPanel(label, chipsHtml) {
    return `
      <div class="practice-filter-panel">
        <div class="practice-filter-row">
          <span class="practice-filter-label">${escapeHtml(label)}</span>
          <div class="practice-filters">${chipsHtml}</div>
        </div>
      </div>
    `;
  }

  function scoreLayer(score) {
    return score.layer || 'basic';
  }

  function recommendedPatternIds(progId) {
    return new Set(
      (textureData.scores || [])
        .filter(s => scoreLayer(s) === 'basic' && s.scope === 'progression' && s.progressionId === progId)
        .map(s => s.patternId)
    );
  }

  function resolveTextureScore(progId, patternId, layer) {
    const scores = (textureData.scores || []).filter(s => scoreLayer(s) === layer);
    if (layer === 'ornament') {
      return scores.find(s => s.patternId === patternId && s.progressionId === '1645') || null;
    }
    return scores.find(s => s.scope === 'progression' && s.progressionId === progId && s.patternId === patternId)
      || scores.find(s => s.scope === 'universal' && s.patternId === patternId)
      || null;
  }

  function renderOrnamentWhy(why) {
    if (!why) return '';
    return `
      <dl class="texture-why">
        <div><dt>基础在做什么</dt><dd>${escapeHtml(why.basic || '')}</dd></div>
        <div><dt>为什么要加这朵花</dt><dd>${escapeHtml(why.why || '')}</dd></div>
        <div><dt>乐理依据</dt><dd>${escapeHtml(why.theory || '')}</dd></div>
        <div><dt>练习时听什么</dt><dd>${escapeHtml(why.listen || '')}</dd></div>
      </dl>
    `;
  }

  function renderTextureCard(score) {
    const pattern = (textureData.patterns || []).find(p => p.id === score.patternId);
    const name = pattern ? pattern.name : score.patternId;
    const image = score.image
      ? `<div class="texture-score-wrap"><img class="texture-score" src="../${escapeHtml(score.image)}" alt="${escapeHtml(score.title)}" loading="lazy"></div>`
      : '';
    return `
      <article class="texture-card">
        <div class="texture-card-head">
          <div>
            <strong>${escapeHtml(score.role)} · ${escapeHtml(name)}</strong>
            <p class="texture-card-title">${escapeHtml(score.title)}</p>
          </div>
          <a class="chip" href="../${escapeHtml(score.file)}">下载谱</a>
        </div>
        ${renderOrnamentWhy(score.why)}
        <p class="texture-hands-line"><span>左</span>${escapeHtml(score.left || '')}<span>右</span>${escapeHtml(score.right || '')}</p>
        ${image}
        <p class="note">${escapeHtml(score.note || score.feel || '')}</p>
      </article>
    `;
  }

  function renderTextureWorkspace(dayTonics) {
    if (!textureData) {
      return renderWorkspaceShell('<p class="note">织体数据加载失败。</p>', dayTonics);
    }
    const prog = progressions.find(p => p.id === progressionId) || progressions[0];
    const patterns = textureData.patterns || [];
    if (!patterns.some(p => p.id === texturePatternId)) {
      texturePatternId = patterns[0] ? patterns[0].id : 'T2';
    }
    const recommended = recommendedPatternIds(prog && prog.id);
    const textureChips = patterns.map(p => `
      <button type="button" class="${p.id === texturePatternId ? 'active' : ''}${recommended.has(p.id) ? ' is-recommended' : ''}" data-texture-pattern="${escapeHtml(p.id)}">
        ${escapeHtml(p.id)} ${escapeHtml(p.name)}
      </button>
    `).join('');
    const score = resolveTextureScore(prog && prog.id, texturePatternId, textureLayer);
    const usingUniversal = textureLayer === 'basic' && score && score.scope === 'universal' && prog && prog.id !== '1645';
    const ornamentMissing = textureLayer === 'ornament' && !score;
    const ornamentOnOtherProg = textureLayer === 'ornament' && score && prog && prog.id !== '1645';
    const layerChips = [
      ['basic', '基础'],
      ['ornament', '加花'],
    ].map(([id, label]) => `
      <button type="button" class="${textureLayer === id ? 'active' : ''}" data-texture-layer="${id}">${label}</button>
    `).join('');
    const body = `
      <p class="note" style="margin:0 0 8px">${escapeHtml(textureData.focus || '')} ${escapeHtml(textureData.order || '')}</p>
      <p class="note practice-pass">过关：${escapeHtml(textureData.pass || '')}</p>
      <div class="practice-filter-panel">
        <div class="practice-filter-row">
          <span class="practice-filter-label">进行</span>
          <div class="practice-filters">${renderProgressionChips()}</div>
        </div>
        <div class="practice-filter-row">
          <span class="practice-filter-label">织体</span>
          <div class="practice-filters">${textureChips}</div>
        </div>
        <div class="practice-filter-row">
          <span class="practice-filter-label">层次</span>
          <div class="practice-filters">${layerChips}</div>
        </div>
      </div>
      <p class="texture-current">${escapeHtml(prog ? prog.code : '')} · ${escapeHtml(texturePatternId)} ${escapeHtml((patterns.find(p => p.id === texturePatternId) || {}).name || '')} · ${textureLayer === 'ornament' ? '加花' : '基础'}${textureLayer === 'basic' && recommended.has(texturePatternId) ? ' · 本进行推荐' : ''}</p>
      ${usingUniversal ? '<p class="note">这条进行还没有单独谱，先用通用结构对照。谱写在 C 大调 1645 上，换进行时左右手跟着和弦走。</p>' : ''}
      ${ornamentOnOtherProg ? '<p class="note">第一批加花先写在 C 大调 1645 上。先对照这张谱，听清加花怎么叠在基础织体上。</p>' : ''}
      ${ornamentMissing ? '<p class="note">这种织体的加花待补充。先练基础谱。</p>' : ''}
      <div class="texture-list">${score ? renderTextureCard(score) : (ornamentMissing ? '' : '<p class="note">这条织体的谱待补充。</p>')}</div>
    `;
    return renderWorkspaceShell(body, dayTonics);
  }

  function refresh() {
    const group = practice.weeklyGroups[dayIndex];
    const dayTonics = drillTonicsForDay(group);

    if (!dayTonics.includes(drillTonic)) {
      drillTonic = defaultDrillTonic(group);
    }

    const dayChips = practice.weeklyGroups.map((g, i) => `
      <button type="button" class="chip ${i === dayIndex ? 'active-green' : ''}" data-day="${i}">${escapeHtml(g.day)}</button>
    `).join('');

    const body = practiceMode === 'progression'
      ? renderProgressionWorkspace(dayTonics)
      : practiceMode === 'texture'
        ? renderTextureWorkspace(dayTonics)
        : renderChordWorkspace(dayTonics);

    root.innerHTML = `
      <p class="crumb"><a href="../">首页</a> / 练习</p>
      <h1>每日练习</h1>
      <p class="lead">先和弦，再进行，最后织体。三块各练一件事：手怎么放、和弦怎么接、同一条进行怎么换弹法。</p>

      <div class="chips">${dayChips}</div>

      <section class="section">
        <div class="fifths-panel">
          <div class="fifths-visual">
            ${renderCircle(group)}
          </div>
          <div class="fifths-meta">
            <h2>${escapeHtml(group.day)} · 今日练习调</h2>
            <p class="note">${escapeHtml(group.note)}</p>
            <p class="fifths-hint">高亮为当日调组。下方可切换和弦、进行、织体，调按钮与当日调组一致。</p>
          </div>
        </div>
      </section>

      ${body}
    `;

    root.querySelectorAll('[data-day]').forEach(btn => {
      btn.addEventListener('click', () => {
        dayIndex = Number(btn.dataset.day);
        const g = practice.weeklyGroups[dayIndex];
        if (!drillTonicsForDay(g).includes(drillTonic)) {
          drillTonic = defaultDrillTonic(g);
        }
        refresh();
      });
    });

    root.querySelectorAll('[data-practice]').forEach(btn => {
      btn.addEventListener('click', () => {
        practiceIndex = Number(btn.dataset.practice);
        refresh();
      });
    });

    root.querySelectorAll('[data-practice-mode]').forEach(btn => {
      btn.addEventListener('click', () => {
        practiceMode = btn.dataset.practiceMode;
        refresh();
      });
    });

    root.querySelectorAll('[data-progression-id]').forEach(btn => {
      btn.addEventListener('click', () => {
        progressionId = btn.dataset.progressionId;
        refresh();
      });
    });

    root.querySelectorAll('[data-texture-pattern]').forEach(btn => {
      btn.addEventListener('click', () => {
        texturePatternId = btn.dataset.texturePattern;
        refresh();
      });
    });

    root.querySelectorAll('[data-texture-layer]').forEach(btn => {
      btn.addEventListener('click', () => {
        textureLayer = btn.dataset.textureLayer;
        refresh();
      });
    });

    root.querySelectorAll('[data-drill-tonic]').forEach(btn => {
      btn.addEventListener('click', () => {
        drillTonic = btn.dataset.drillTonic;
        refresh();
      });
    });
  }

  drillTonic = defaultDrillTonic(practice.weeklyGroups[dayIndex]);
  refresh();
})();
