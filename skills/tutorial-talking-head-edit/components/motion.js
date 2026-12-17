/* Each renderer samples an absolute, zero-based frame. No playback clock or audio side effects. */
(() => {
  'use strict';
  const check = (ok, message) => { if (!ok) throw new RangeError(message) };
  const frame = value => Number.isSafeInteger(value) && value >= 0;
  const rate = value => check(Number.isFinite(value) && value > 0, '需要正数帧率');
  const linear = t => t;
  const smooth = t => t < .5 ? 4*t**3 : 1 - 4*(1-t)**3;
  const steep = t => t<.5 ? 8*t**4 : 1-8*(1-t)**4;
  const sine = t => (1 - Math.cos(Math.PI*t)) / 2;
  const out = t => 1 - (1-t)**3;
  const progress = (t, start, duration, ease = linear) =>
    ease(Math.max(0, Math.min(1, (t-start) / duration)));
  const mix = (a,b,t) => a+(b-a)*t;

  function intervals(items) {
    for (const [i, {start,end}] of items.entries()) {
      check(frame(start) && frame(end) && start < end && (!i || start >= items[i-1].end),
            '请检查第 ' + (i+1) + ' 段起止帧或重叠');
    }
  }

  // One live number. Hold its previous target in gaps, never append a separate result.
  function counter(node, {fps, from, steps}) {
    rate(fps);
    check(Number.isSafeInteger(from) && steps.length, '需要起始整数与目标序列');
    intervals(steps);
    const easing = {smooth, sine, linear};
    for (const {value,ease='smooth'} of steps) {
      check(Number.isSafeInteger(value) && Object.hasOwn(easing,ease), '检查目标整数和缓动名');
    }
    node.classList.add('tm-count');
    return f => {
      let value = from;
      for (const step of steps) {
        if (f < step.start) break;
        value = Math.round(mix(value, step.value,
          progress(f,step.start,step.end-step.start,easing[step.ease || 'smooth'])));
      }
      const last = steps[steps.length-1];
      const t = (f-last.end)/fps;
      const lead = Math.min(.09,(last.end-last.start)/fps);
      const up = progress(t,-lead,.06+lead,out);
      const settle = progress(t,.06,.19,out);
      node.textContent = String(value);
      node.style.fontSize = (143+53*up-6*settle)+'px';
      node.style.fontWeight = String(Math.round(810+90*up));
      node.style.transform = 'translateY('+(-23*up+3*settle)+'px)';
      return value;
    };
  }

  // Unicode 17.0, kept in sync with scripts/check_captions.py. Exclude iteration marks and radicals.
  const han = /[\u3007\u3021-\u3029\u3038-\u303A\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFA6D\uFA70-\uFAD9\u{20000}-\u{2A6DF}\u{2A700}-\u{2B81D}\u{2B820}-\u{2CEAD}\u{2CEB0}-\u{2EBE0}\u{2EBF0}-\u{2EE5D}\u{2F800}-\u{2FA1D}\u{30000}-\u{3134A}\u{31350}-\u{33479}]/gu;

  // Caption cues use exclusive end frames. Measure with the actual loaded font.
  function caption(node, {cues, maxHan=13}) {
    intervals(cues);
    check(Number.isSafeInteger(maxHan) && maxHan>0, '字数上限无效');
    for (const [i,{text}] of cues.entries()) {
      check(typeof text==='string' && text.trim() && !/[\r\n\u2028\u2029]/u.test(text)
        && (text.match(han)||[]).length<=maxHan, '第 '+(i+1)+' 条字幕需按语义分段');
    }
    node.classList.add('tm-caption');
    return f => {
      const current = cues.find(({start,end})=>start<=f && f<end);
      node.hidden = !current;
      node.textContent = current?.text || '';
      if (current) {
        check(node.clientWidth>0, '请挂载到可见画布后再测量字幕');
        check(node.scrollWidth<=node.clientWidth, '第 '+current.start+' 帧字幕过宽，请分段');
      }
      return node.textContent;
    };
  }

  // Visible tokens and physical keystrokes can have different cadences (IME input).
  function typing(node, {fps, tokens, taps=tokens.map(x=>x.frame), sampleRate=48000, origin=0, peak=0}) {
    rate(fps);
    check(frame(origin) && frame(peak) && frame(sampleRate) && sampleRate>0, '采样参数无效');
    const ordered = arr => arr.every((n,i)=>frame(n) && n>=origin && (!i || arr[i-1]<n));
    check(tokens.length && ordered(tokens.map(x=>x.frame)) &&
          tokens.every(x=>typeof x.text==='string' && x.text.length) && ordered(taps), '检查出字与按键帧顺序');
    const events = taps.map(f => {
      const localSample = Math.round(f*sampleRate/fps) - Math.round(origin*sampleRate/fps);
      check(localSample>=peak, '请提前音轨起点以容纳瞬态前的声音');
      return {frame:f, seconds:f/fps, localSample, firstSample:localSample-peak};
    });
    const seek = f => {
      node.textContent = tokens.filter(x=>x.frame<=f).map(x=>x.text).join('');
      return node.textContent;
    };
    return {seek, events};
  }

  // Independent bars and captures move together. 908 px local design width.
  function handoff(previous, next, {at,fps}) {
    rate(fps);
    check(frame(at) && previous!==next, '需要两个独立窗口与起始帧');
    const pose = (el,x,y,s,rx,ry,alpha,z) => {
      el.style.zIndex = z;
      el.style.opacity = alpha;
      el.style.visibility = alpha>0 ? 'visible':'hidden';
      el.style.transform = 'perspective(1320px) translate('+x+'px,'+y+'px) rotateY('+ry+
        'deg) rotateX('+rx+'deg) scale('+s+')';
    };
    return f => {
      const t = (f-at)/fps;
      const a = progress(t,0,.40,smooth);
      const b = 1-progress(t,.02,.44,out);
      pose(previous,-203*a,53*a,1-.21*a,4*a,11*a,1-progress(t,.25,.14,smooth),1);
      pose(next,850*b,-83*b,1-.24*b,5*b,-11*b,t>=.02 ? 1:0,2);
    };
  }

  // Keep the original front sharp. Rear cards in DOM order: most distant first.
  function fan(panel, {at,fps,side}) {
    rate(fps);
    const inward = side==='left' ? 1 : -1;
    const backs = [...panel.querySelectorAll('.tm-back')].reverse();
    check(frame(at) && ['left','right'].includes(side) && backs.length>0 && backs.length<=4,
          '请指定左右方向和一至四张后卡');
    return f => {
      const t = (f-at)/fps;
      const p = progress(t,.03,.54,steep);
      const q = progress(t,.57,.54,out);
      const r = progress(t,1.11,3.34,sine);
      const x = inward*(64*p-14.5*q+3*r);
      const y = -38*p-.5*q-9*r;
      panel.style.transform = 'translate('+x+'px,'+y+'px) scale('+(1-.2464*p+.0464*q+.0224*r)+')';
      backs.forEach((card,i) => {
        const d = i+1;
        const u = progress(t,.31+d*.092,.57,x=>1-(1-x)**4);
        const k = d*u;
        card.style.opacity = (.96-i*.104)*u;
        card.style.transform = 'translate('+(-inward*k*50)+'px,'+(k*10)+'px) rotate('+
          (-inward*k*3.7)+'deg) scale('+(1-k*.036)+')';
      });
    };
  }
  // Three shot thumbnails from the source. Playback timing comes exclusively from cuts.
  function breakdown(root, {fps, cues, cuts, shots, text}) {
    rate(fps);
    const {script, caption, effects, rhythm} = cues;
    const marks = [script,caption,effects,rhythm,...cuts];
    check(cuts.length===4 && marks.every((n,i)=>frame(n) && (!i || marks[i-1]<n)),
          '按顺序提供四个拆解帧和三镜的四个边界帧');
    check(shots.length===3 && shots.every(s=>s.label && s.image?.cloneNode) && text, '需要三张分镜、标签及字幕');
    check(!root.querySelector('.tm-source'), '同一拆解容器只初始化一次');
    root.classList.add('tm-break');
    function add(parent, cls, label='') {
      const el = document.createElement('div');
      el.className = cls;
      el.textContent = label;
      parent.append(el);
      return el;
    }
    const film = add(root,'tm-source');
    const video = root.querySelector(':scope > video');
    if (video) film.append(video);
    const stills = shots.map(({image})=>video ? null : film.appendChild(image.cloneNode(true)));
    const tracks = ['脚本','字幕','动效','节奏'].map((label,i)=>add(root,'tm-track tm-t'+i,label));
    const steps = shots.map(({image,label},i)=>{
      const el = add(root,'tm-step');
      el.style.left = (512+i*130)+'px';
      el.append(image.cloneNode(true));
      add(el,'tm-tag',label);
      return el;
    });
    const copy = add(root,'tm-copy',text);
    const wave = add(root,'tm-wave');
    const bars = [10,15,26,18,33,51,30,22,36,31,17,42,58,38,22,29,16,9,14,23,38,23,10]
      .map(h=>{const bar=add(wave,'tm-bar');bar.style.height=h+'px';return bar});
    const strip = add(root,'tm-strip');
    const beats = shots.map(({image})=>{
      const beat = add(strip,'tm-beat');
      beat.append(image.cloneNode(true));
      return beat;
    });
    const head = add(strip,'tm-head');
    return f => {
      const since = at=>(f-at)/fps;
      const t = since(script);
      const shift = 1-progress(t,-.39,.39,steep);
      film.style.transform = 'translate('+(266*shift)+'px,'+(57*shift)+'px) scale('+(1+.22*shift)+')';
      tracks.forEach((lane,i)=>lane.style.opacity=progress(since(marks[i]),[.27,.18,.18,.16][i],.36,out));
      steps.forEach((step,i)=>{
        const local = t-i*.104;
        const u = 1-progress(local,0,.43,steep);
        step.style.opacity = local<0?0:1-.32*u;
        step.style.transform = 'translate('+((-380-i*130)*u)+'px,'+(184*u)+'px) scale('+(1+.09*u)+')';
        step.lastChild.style.opacity = progress(local,.30,.22,out);
      });
      // One shared object moves from the source to each track, including on reverse seeks.
      [copy,wave,strip].forEach((el,i)=>{
        const time = since(marks[i+1]);
        const p = progress(time,0,i===2 ? .48 : .45,steep);
        el.style.opacity = i===2?p:progress(time,[-.34,-.6][i],.2,out);
        el.style.transform = 'translate('+((i===2?511:513)*(p-1))+'px,'+([235,19,2][i]*(1-p))+'px)';
        if(!i) el.style.backgroundColor = 'rgba(73,59,47,'+p+')';
        if(i===1) el.style.color = 'rgb('+[56,92,73].map(v=>mix(255,v,p)).join(',')+')';
      });
      bars.forEach((bar,i)=>{
        const phase = progress(since(effects),.42+.013*i,1.12);
        bar.style.transform = 'scaleY('+(.775+.225*Math.cos(4*Math.PI*phase))+')';
      });
      const active = f<cuts[1]?0:f<cuts[2]?1:2;
      beats.forEach((beat,i)=>{
        beat.classList.toggle('tm-active',f>=cuts[0] && i===active);
        if(stills[i]) stills[i].style.display = i===active?'block':'none';
      });
      const u = progress(f,cuts[active],cuts[active+1]-cuts[active]);
      head.style.left = (active*128+u*118)+'px';
      head.style.opacity = f<cuts[0]?0:1-progress(since(cuts[3]),0,.18);
      return active;
    };
  }
  window.TutorialMotion = Object.freeze({counter,caption,typing,handoff,fan,breakdown});
})();
