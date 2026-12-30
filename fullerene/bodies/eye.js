// The eye and the hand, for any web page.
//
// look(doc) lists what is on the screen as plain records: a role, some words, a place and a
// state. act(doc, action) clicks, types or chooses. Nothing here knows about any task.
window.eye = (() => {
  const MOST = 120;  // records kept from one screen; `cut` says when there were more
  const LONG = 240;  // characters of text kept from one element
  const WHOLE = 4000;  // characters kept of what a box holds
  const SKIP = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE', 'BR', 'DEFS', 'TITLE', 'OPTION', 'OPTGROUP']);
  const ACTIVE = new Set(['A', 'BUTTON', 'INPUT', 'TEXTAREA', 'SELECT']);
  const SHAPES = new Set(['rect', 'circle', 'ellipse', 'polygon', 'path', 'line', 'text', 'tspan', 'image']);
  const tidy = (s) => (s || '').replace(/\s+/g, ' ').trim().slice(0, LONG);

  const ownText = (el) => {
    let out = '';
    for (const n of el.childNodes) if (n.nodeType === 3) out += n.data + ' ';
    return tidy(out);
  };

  const nameOf = (el) => {  // what a person would call this box: its label, or the words before it
    if (el.labels && el.labels.length) {
      const t = tidy(el.labels[0].textContent);
      if (t) return t;
    }
    const said = el.getAttribute('aria-label') || el.getAttribute('placeholder') || el.getAttribute('title')
      || el.getAttribute('alt');
    if (said) return tidy(said);
    for (let p = el.previousSibling, far = 0; p && far < 3; p = p.previousSibling, far++) {
      const t = tidy(p.textContent);
      if (t) return t.slice(-60);
    }
    return '';
  };

  // A date or time box takes what a person would type, though the page keeps it another way.
  const two = (n) => ('0' + n).slice(-2);
  const asKept = (el, text) => {
    if (el.type === 'date') {
      const m = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(text.trim());
      return m ? m[3] + '-' + two(m[1]) + '-' + two(m[2]) : text;
    }
    if (el.type === 'time') {
      const m = /^(\d{1,2}):(\d{2})\s*([ap])m$/i.exec(text.trim());
      return m ? two((m[1] % 12) + (m[3].toLowerCase() === 'p' ? 12 : 0)) + ':' + m[2] : text;
    }
    return text;
  };
  const held = (el) => (el.__typed && el.__typed.kept === el.value && el.value ? el.__typed.text : el.value || '').slice(0, WHOLE);

  const roleOf = (el) => {
    const tag = el.tagName.toLowerCase();
    if (tag === 'input') return 'input_' + (el.type || 'text');
    return el.getAttribute('role') || tag;
  };

  function look(doc, ignore) {
    const win = doc.defaultView, seen = [], out = [];
    const active = doc.__left || doc.activeElement, high = win.innerHeight, wide = win.innerWidth;
    let cut = 0;
    const latest = doc.__latest && doc.__latest.life === doc.__life ? doc.__latest.mark : null;
    const add = (node, el, role, text, rect, extra) => {
      if (out.length >= MOST) { cut++; return -1; }
      const touched = el.__touched && el.__touched.life === doc.__life ? el.__touched.times : 0;
      out.push(Object.assign({
        role, text, name: '', value: '', id: tidy(el.id), kind: tidy(typeof el.className === 'string' ? el.className
          : (el.className && el.className.baseVal) || ''),
        x: rect.left, y: rect.top, w: rect.width, h: rect.height,
        on: false, focus: el === active, off: !!el.disabled, fixed: !!el.readOnly, touched, up: -1,
        last: latest !== null && latest === (role === 'option' ? node : el), colour: '', hand: false,
      }, extra));
      seen.push({ node, el });
      return out.length - 1;
    };
    const walk = (el, up) => {
      if (SKIP.has(el.tagName.toUpperCase()) || (ignore && ignore.includes(el.id))) return;
      const style = win.getComputedStyle(el);
      if (style.display === 'none' || style.visibility === 'hidden' || +style.opacity === 0) return;
      const rect = el.getBoundingClientRect(), tag = el.tagName;
      const visible = rect.width > 0 && rect.height > 0;
      const listed = out.length;
      let me = up;
      if (visible) {
        const kids = el.children.length, text = ownText(el), active_ = ACTIVE.has(tag);
        const hand = style.cursor === 'pointer';
        const shape = SHAPES.has(tag);
        const alone = kids === 0;
        if (active_ || shape || (alone && (text || hand || rect.width * rect.height < 20000))) {
          const extra = {
            name: active_ && tag !== 'BUTTON' && tag !== 'A' ? nameOf(el) : tidy(el.getAttribute('aria-label') || el.getAttribute('alt') || ''),
            on: !!(el.checked || el.getAttribute('aria-selected') === 'true' || el.getAttribute('aria-expanded') === 'true'),
            value: tag === 'SELECT' ? tidy((el.selectedOptions[0] || {}).text)
              : (tag === 'INPUT' || tag === 'TEXTAREA') && el.type !== 'checkbox' && el.type !== 'radio' ? held(el) : '',
            colour: shape ? (el.getAttribute('fill') || style.fill || '') : (style.backgroundColor === 'rgba(0, 0, 0, 0)' ? '' : style.backgroundColor),
            up, hand,
          };
          let words = text || (tag === 'BUTTON' || tag === 'A' ? tidy(el.textContent) : '');
          if (tag === 'INPUT' && (el.type === 'submit' || el.type === 'button')) words = tidy(el.value);
          me = add(el, el, roleOf(el), words, rect, extra);
          if (tag === 'SELECT') {
            for (const o of el.options) {
              add(o, el, 'option', tidy(o.text), rect, { up: me, on: o.selected, value: '', name: extra.name });
            }
            return;
          }
          if (tag === 'BUTTON' || tag === 'A') return;
        } else if (text) {  // words that sit beside other elements: each run is its own thing
          for (const n of el.childNodes) {
            if (n.nodeType !== 3 || !tidy(n.data)) continue;
            const range = doc.createRange();
            range.selectNodeContents(n);
            const r = range.getClientRects()[0];
            if (r && r.width > 0 && r.height > 0) add(n, el, 'words', tidy(n.data), r, { up, hand });
          }
        }
      }
      for (const kid of el.children) walk(kid, me);
      // A tile with nothing readable on it that still invites a click, like a card face down.
      if (visible && out.length === listed && style.cursor === 'pointer') {
        add(el, el, roleOf(el), '', rect, { up, hand: true, colour: style.backgroundColor });
      }
    };
    walk(doc.body, -1);
    doc.__seen = seen;
    for (const e of out) {  // out of view until scrolled to
      e.away = e.y + e.h <= 0 || e.y >= high || e.x + e.w <= 0 || e.x >= wide;
    }
    return { items: out, cut };
  }

  const fire = (el, view, kinds, at) => {
    for (const kind of kinds) {
      const Kind = kind.startsWith('pointer') ? view.PointerEvent : view.MouseEvent;
      el.dispatchEvent(new Kind(kind, Object.assign({ bubbles: true, cancelable: true, view, button: 0, detail: 1 }, at)));
    }
  };

  function act(doc, action) {
    const target = (doc.__seen || [])[action.at];
    if (!target) return false;
    const { node, el } = target, view = doc.defaultView;
    if (!el.isConnected) return false;
    const mark = action.role === 'option' ? node : el;
    const before = mark.__touched && mark.__touched.life === doc.__life ? mark.__touched.times : 0;
    mark.__touched = { life: doc.__life, times: before + 1 };
    doc.__latest = { life: doc.__life, mark };
    if (action.do === 'type') {
      if (el.readOnly || el.disabled) return false;
      el.focus({ preventScroll: true, focusVisible: false });
      const box = el.tagName === 'TEXTAREA' ? view.HTMLTextAreaElement : view.HTMLInputElement;
      Object.getOwnPropertyDescriptor(box.prototype, 'value').set.call(el, asKept(el, action.text));
      el.__typed = { text: action.text, kept: el.value };
      const key = { bubbles: true, cancelable: true, key: action.text.slice(-1) };
      el.dispatchEvent(new view.KeyboardEvent('keydown', key));
      el.dispatchEvent(new view.InputEvent('input', { bubbles: true, data: action.text, inputType: 'insertText' }));
      el.dispatchEvent(new view.KeyboardEvent('keyup', key));
      el.dispatchEvent(new view.Event('change', { bubbles: true }));
      return true;
    }
    if (el.tagName === 'SELECT' && node !== el) {
      el.focus({ preventScroll: true, focusVisible: false });
      el.selectedIndex = Array.prototype.indexOf.call(el.options, node);
      el.dispatchEvent(new view.Event('input', { bubbles: true }));
      el.dispatchEvent(new view.Event('change', { bubbles: true }));
      return true;
    }
    if (el.getBoundingClientRect().top >= view.innerHeight || el.getBoundingClientRect().bottom <= 0) {
      el.scrollIntoView({ block: 'center' });
    }
    let r = el.getBoundingClientRect();
    if (node.nodeType === 3) {
      const range = doc.createRange();
      range.selectNodeContents(node);
      r = range.getClientRects()[0] || r;
    }
    const at = { clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 };
    fire(el, view, ['pointerover', 'mouseover', 'mousemove', 'pointerdown', 'mousedown'], at);
    const holds = el.closest && el.closest('input,textarea,select,button,a,[tabindex]');
    if (holds && holds.focus) holds.focus({ preventScroll: true, focusVisible: false });
    else if (doc.activeElement && doc.activeElement.blur) doc.activeElement.blur();
    fire(el, view, ['pointerup', 'mouseup', 'click'], at);
    return true;
  }

  return { look, act };
})();
