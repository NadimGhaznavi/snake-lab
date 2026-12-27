/* BMUml · Offline USDP diagrams for BMForge. */
((window, engine) => {
  'use strict';

  const VERSION = '1.5.0';
  const roles = ['actor', 'boundary', 'control', 'entity'];
  const diagramTypes = {
    collaboration: 'collaboration', useCase: 'use-case', analysis: 'analysis-class',
    sequence: 'sequence', design: 'design-class', activity: 'activity',
    component: 'component', deployment: 'deployment'
  };
  const associationClass = 'association-class';
  const classRelations = ['association', 'generalization', 'dependency', 'aggregation', 'composition', 'realization'];
  const activityKinds = ['initial', 'action', 'decision', 'merge', 'fork', 'join', 'final'];
  const messageKinds = ['call', 'signal', 'reply'];
  const fragmentOperators = { alt: 'alt', loop: 'loop' };
  const en = {
    titles: {
      collaboration: 'Analysis collaboration', 'use-case': 'Use cases', 'analysis-class': 'Analysis classes',
      sequence: 'Sequence', 'design-class': 'Design classes', activity: 'Activity',
      component: 'Components', deployment: 'Deployment'
    },
    fit: 'Fit', reset: 'Reset', zoomIn: 'Zoom in', zoomOut: 'Zoom out',
    help: 'Arrow keys move focus. Enter selects. Escape clears. Shift and arrows pan. Plus and minus zoom. F fits. R resets.',
    INVALID_CONTAINER: 'Expected one connected, empty container with a visible size.',
    INVALID_DATA: 'Expected a diagram object.', INVALID_ARRAY: 'Expected an array.',
    INVALID_TEXT: 'Expected a nonempty string.', EMPTY: 'At least one participant is required.',
    DUPLICATE_ID: 'ID already used in this view.', UNSUPPORTED_TYPE: 'Unsupported element type.',
    MISSING_ENDPOINT: 'Unknown endpoint.', MISSING_LINK: 'Unknown link.',
    INVALID_OPERANDS: 'An alt needs at least two guarded operands and a loop needs exactly one.',
    INVALID_SPAN: 'Use nonempty, consecutive message IDs in sequence order without overlap.',
    EMPTY_VIEW: 'At least one element is required.', INVALID_RELATION: 'Invalid endpoints for this relationship.',
    ENDPOINT_MISMATCH: 'Message endpoints must match the link in either direction.',
    SELF_LINK: 'This relationship needs two distinct endpoints.',
    INVALID_POSITION: 'Expected finite x and y within ten million diagram units of the origin.',
    CONFLICT: 'Fixed participant positions overlap.', NO_SPACE: 'No readable route between these positions.',
    UNKNOWN_ID: 'Unknown element.', UNKNOWN_EVENT: 'Expected select and a callback.',
    DESTROYED: 'This diagram has been destroyed.', ENGINE: 'Load the bundled Cytoscape.js 3.34.3 first.'
  };
  class BMUmlError extends Error {
    constructor(code, path, ids) {
      super(path + ' — ' + en[code] + (ids.length ? ' (' + ids.join(', ') + ')' : ''));
      this.name = 'BMUmlError';
      Object.assign(this, { code, path, ids });
    }
  }
  function fail(code, path, ...ids) { throw new BMUmlError(code, path, ids); }

  function text(value, path) {
    if (typeof value !== 'string' || !value.trim()) fail('INVALID_TEXT', path);
    return value;
  }
  // Project only the public fields. Caller IDs never enter selectors or SVG markup.
  function read(input) {
    if (!input || typeof input !== 'object') fail('INVALID_DATA', 'view');
    const type = input.type;
    if (!Object.values(diagramTypes).includes(type)) fail('UNSUPPORTED_TYPE', 'type');
    const title = input.title === undefined ? en.titles[type] : text(input.title, 'title');
    const items = new Map(), participants = [], links = [], messages = [], notes = [];
    const model = { type, title, participants, links, messages, notes, items };
    function add(v, path, expected, fields) {
      if (!v || typeof v !== 'object' || Array.isArray(v)) fail('INVALID_DATA', path);
      const id = text(v.id, path + '.id');
      if (items.has(id)) fail('DUPLICATE_ID', path + '.id', id);
      if (expected && v.type !== undefined && v.type !== expected) fail('UNSUPPORTED_TYPE', path + '.type', id);
      const item = { id, type: expected || v.type };
      if (v.modelId !== undefined) item.modelId = text(v.modelId, path + '.modelId');
      // Reserve the owner ID before validating nested class members.
      items.set(id, item);
      return Object.assign(item, fields(v, path));
    }
    function collect(key, expected, list, fields, { source = input, prefix = '', optional = false } = {}) {
      const data = source[key] === undefined && optional ? [] : source[key];
      if (!Array.isArray(data)) fail('INVALID_ARRAY', prefix + key);
      for (const [index, v] of data.entries())
        list.push(add(v, prefix + key + '[' + index + ']', expected, fields));
    }
    if (type !== diagramTypes.collaboration) {
      readProjection(input, model, collect, add);
      return model;
    }
    collect('participants', null, participants, (v, p) => {
      if (!roles.includes(v.type)) fail('UNSUPPORTED_TYPE', p + '.type', v.id);
      const data = {};
      if (v.type === 'actor' || v.name !== undefined) data.name = text(v.name, p + '.name');
      if (v.type !== 'actor') data.className = text(v.className, p + '.className');
      if (v.position !== undefined) {
        const { x, y } = v.position || {};
        if (![x, y].every(n => Number.isFinite(n) && Math.abs(n) <= 1e7)) fail('INVALID_POSITION', p + '.position', v.id);
        data.position = { x, y };
      }
      return data;
    });
    if (!participants.length) fail('EMPTY', 'participants');
    collect('links', 'link', links, (v, p) => {
      for (const k of ['source', 'target']) {
        if (!roles.includes(items.get(v[k])?.type)) fail('MISSING_ENDPOINT', p + '.' + k, v.id);
      }
      if (v.source === v.target) fail('SELF_LINK', p, v.id);
      return { source: v.source, target: v.target };
    });
    collect('messages', 'message', messages, (v, p) => {
      const { link, from, to } = v, edge = items.get(link);
      if (edge?.type !== 'link') fail('MISSING_LINK', p + '.link', v.id);
      const ends = [edge.source, edge.target];
      if (!(ends.includes(from) && ends.includes(to) && from !== to))
        fail('ENDPOINT_MISMATCH', p + (ends.includes(from) ? '.to' : '.from'), v.id, link);
      return { link, from, to, number: text(v.number, p + '.number'), label: text(v.label, p + '.label') };
    });
    collect('notes', 'note', notes, (v, p) => {
      if (!items.has(v.target) || items.get(v.target).type === 'note') fail('UNKNOWN_ID', p + '.target', v.id);
      return { target: v.target, text: text(v.text, p + '.text') };
    }, { optional: true });
    return model;
  }

  // A host can index unopened views without creating a canvas for each one.
  function references(input) {
    return [...read(input).items.values()].filter(item => item.modelId !== undefined)
      .map(({ id, type, modelId }) => ({ id, type, modelId }));
  }

  function validRelation(diagram, kind, a, b) {
    if (diagram === diagramTypes.useCase) {
      if (kind === 'association') return a !== b;
      if (kind === 'generalization') return a === b;
      return a === 'use-case' && b === 'use-case';
    }
    if (kind === 'deploy') return a === 'node' && b === 'artifact';
    if (kind === 'communication') return a === 'node' && b === 'node';
    if (kind === 'flow') return a !== 'final' && b !== 'initial';
    return true;
  }

  function readProjection(input, model, collect, add) {
    const { type, participants, links, messages } = model;
    const classView = type === diagramTypes.analysis || type === diagramTypes.design;
    const named = (v, p) => ({ name: text(v.name, p + '.name') });
    const optional = (v, p, key) => v[key] === undefined ? {} : { [key]: text(v[key], p + '.' + key) };
    const requireNodes = key => {
      if (!input[key].length) fail('EMPTY_VIEW', key);
    };
    let allowed;
    switch (type) {
      case diagramTypes.useCase:
        collect('actors', 'actor', participants, named);
        collect('useCases', 'use-case', participants, named);
        requireNodes('useCases');
        if (input.subject !== undefined) model.subject = add(input.subject, 'subject', 'subject', named);
        allowed = ['association', 'include', 'extend', 'generalization'];
        break;
      case diagramTypes.analysis:
      case diagramTypes.design:
        collect('classes', null, participants, (v, p) => {
          const classType = v.type === undefined ? 'class' : v.type;
          if (classType !== 'class' && classType !== associationClass) fail('UNSUPPORTED_TYPE', p + '.type', v.id);
          const result = { type: classType, ...named(v, p), ...optional(v, p, 'stereotype') };
          if (type === diagramTypes.analysis && !roles.slice(1).includes(v.stereotype))
            fail('UNSUPPORTED_TYPE', p + '.stereotype', v.id);
          if (classType === associationClass) {
            const placement = v.namePlacement === undefined ? 'box' : v.namePlacement;
            if (!['box', 'path', 'both'].includes(placement)) fail('INVALID_DATA', p + '.namePlacement', v.id);
            if (v.label !== undefined) fail('INVALID_DATA', p + '.label', v.id);
            Object.assign(result, { namePlacement: placement, source: v.source, target: v.target },
              optional(v, p, 'sourceMultiplicity'), optional(v, p, 'targetMultiplicity'));
          }
          for (const [key, kind] of [['attributes', 'attribute'], ['operations', 'operation']]) {
            result[key] = [];
            collect(key, kind, result[key], (member, path) => ({
              owner: v.id, label: text(member.label, path + '.label')
            }), { source: v, prefix: p + '.', optional: true });
          }
          return result;
        });
        requireNodes('classes');
        allowed = classRelations;
        break;
      case diagramTypes.sequence:
        collect('lifelines', 'lifeline', participants, named);
        requireNodes('lifelines');
        break;
      case diagramTypes.activity:
        collect('nodes', null, participants, (v, p) => {
          if (!activityKinds.includes(v.type)) fail('UNSUPPORTED_TYPE', p + '.type', v.id);
          return v.type === 'action' ? named(v, p) : optional(v, p, 'name');
        });
        requireNodes('nodes');
        allowed = ['flow'];
        break;
      case diagramTypes.component:
        collect('components', 'component', participants, named);
        collect('interfaces', 'interface', participants, named, { optional: true });
        requireNodes('components');
        allowed = ['dependency', 'realization'];
        break;
      case diagramTypes.deployment:
        collect('nodes', 'node', participants, named);
        collect('artifacts', 'artifact', participants, named, { optional: true });
        requireNodes('nodes');
        allowed = ['communication', 'deploy', 'dependency'];
        break;
    }
    const endpoints = new Map(participants.map(v => [v.id, v.type]));
    function endpoint(v, p, key) {
      if (!endpoints.has(v[key])) fail('MISSING_ENDPOINT', p + '.' + key, v.id);
      return endpoints.get(v[key]);
    }
    // Resolve forward references after all classes, including the boxes of
    // other association classes, are known. Both aspects share one item.
    if (classView) participants.forEach((item, i) => {
      if (item.type !== associationClass) return;
      const path = 'classes[' + i + ']';
      for (const key of ['source', 'target']) {
        endpoint(item, path, key);
        if (item[key] === item.id) fail('INVALID_RELATION', path + '.' + key, item.id);
      }
      if (item.source === item.target) fail('SELF_LINK', path, item.id);
      links.push(item);
    });
    if (type === diagramTypes.sequence) {
      collect('messages', 'message', messages, (v, p) => {
        endpoint(v, p, 'from');
        endpoint(v, p, 'to');
        const kind = v.kind === undefined ? 'call' : v.kind;
        if (!messageKinds.includes(kind)) fail('UNSUPPORTED_TYPE', p + '.kind', v.id);
        return { from: v.from, to: v.to, kind, label: text(v.label, p + '.label'), ...optional(v, p, 'number') };
      });
      model.guards = readFragments(input.fragments, messages);
      return;
    }
    const activity = type === diagramTypes.activity;
    collect(activity ? 'flows' : 'relationships', activity ? 'flow' : null, links, (v, p) => {
      const kind = activity ? 'flow' : v.type;
      if (!allowed.includes(kind)) fail('UNSUPPORTED_TYPE', p + '.type', v.id);
      const a = endpoint(v, p, 'source'), b = endpoint(v, p, 'target');
      if (v.source === v.target) fail('SELF_LINK', p, v.id);
      if (!validRelation(type, kind, a, b))
        fail('INVALID_RELATION', p, v.id, v.source, v.target);
      const edge = { source: v.source, target: v.target, ...optional(v, p, activity ? 'guard' : 'label') };
      if (classView && ['association', 'aggregation', 'composition'].includes(kind))
        Object.assign(edge, optional(v, p, 'sourceMultiplicity'), optional(v, p, 'targetMultiplicity'));
      return edge;
    });
  }

  // Frames describe existing rows. Keep their context separate from selectable items.
  function readFragments(fragments = [], messages) {
    if (!Array.isArray(fragments)) fail('INVALID_ARRAY', 'fragments');
    const positions = new Map(messages.map((item, i) => [item.id, i]));
    const guards = new Map();
    let previous = -1;
    for (const [i, fragment] of fragments.entries()) {
      const path = 'fragments[' + i + ']';
      if (!fragment || typeof fragment !== 'object' || Array.isArray(fragment)) fail('INVALID_DATA', path);
      const { operator, operands } = fragment;
      if (!Object.values(fragmentOperators).includes(operator)) fail('UNSUPPORTED_TYPE', path + '.operator');
      if (!Array.isArray(operands)) fail('INVALID_ARRAY', path + '.operands');
      if (operator === fragmentOperators.alt ? operands.length < 2 : operands.length !== 1)
        fail('INVALID_OPERANDS', path + '.operands');
      for (const [j, operand] of operands.entries()) {
        const p = path + '.operands[' + j + ']';
        if (!operand || typeof operand !== 'object' || Array.isArray(operand)) fail('INVALID_DATA', p);
        const guard = text(operand.guard, p + '.guard');
        const ids = operand.messageIds;
        if (!Array.isArray(ids)) fail('INVALID_ARRAY', p + '.messageIds');
        if (!ids.length) fail('INVALID_SPAN', p + '.messageIds');
        for (const [k, value] of ids.entries()) {
          const field = p + '.messageIds[' + k + ']';
          const id = text(value, field), index = positions.get(id);
          if (index === undefined) fail('UNKNOWN_ID', field, id);
          const first = j === 0 && k === 0;
          if (first ? index <= previous : index !== previous + 1) fail('INVALID_SPAN', field, id);
          guards.set(id, { operator, guard, first, startsOperand: k === 0,
            last: j === operands.length - 1 && k === ids.length - 1 });
          previous = index;
        }
      }
    }
    return guards;
  }

  // All coordinates below are diagram units, before zoom and pan.
  const font = '15px "DejaVu Sans", Arial, sans-serif', lineHeight = 20;
  const context = document.createElement('canvas').getContext('2d');
  const measure = s => Math.ceil(context.measureText(s).width);
  function wrap(value, limit, bold = false) {
    context.font = bold ? '700 ' + font : font;
    const lines = [];
    for (const paragraph of value.split(/\r?\n/)) {
      let row = '';
      for (const word of paragraph.split(/\s+/)) {
        if (row && measure(row + ' ' + word) > limit) { lines.push(row); row = ''; }
        if (row) row += ' ';
        for (const letter of word) {
          if (measure(row + letter) > limit) { lines.push(row); row = ''; }
          row += letter;
        }
      }
      lines.push(row);
    }
    return { lines, bold, w: Math.max(...lines.map(measure)) + 6, h: lines.length * lineHeight };
  }
  const box = (x, y, w, h) => ({ x, y, w, h });
  const intersects = (a, b, pad = 0) => Math.abs(a.x - b.x) * 2 < a.w + b.w + pad * 2 &&
                                        Math.abs(a.y - b.y) * 2 < a.h + b.h + pad * 2;
  const segment = (a, b) => box((a.x + b.x) / 2, (a.y + b.y) / 2, Math.abs(a.x - b.x), Math.abs(a.y - b.y));
  function hitsSegment(point, a, b, tolerance) {
    const dx = b.x - a.x, dy = b.y - a.y;
    const projection = ((point.x - a.x) * dx + (point.y - a.y) * dy) / (dx * dx + dy * dy || 1);
    const t = Math.max(0, Math.min(1, projection));
    return Math.hypot(point.x - a.x - t * dx, point.y - a.y - t * dy) <= tolerance;
  }
  function bounds(boxes) {
    const left = Math.min(...boxes.map(b => b.x - b.w / 2)), right = Math.max(...boxes.map(b => b.x + b.w / 2));
    const top = Math.min(...boxes.map(b => b.y - b.h / 2)), bottom = Math.max(...boxes.map(b => b.y + b.h / 2));
    return box((left + right) / 2, (top + bottom) / 2, right - left, bottom - top);
  }

  // Try short orthogonal routes first. Outer tracks let links pass occupied bands.
  function* routes(a, b, outer, step, fanOut = true) {
    if (a.x === b.x || a.y === b.y) yield [a, b];
    if (a.x !== b.x && a.y !== b.y) {
      for (const f of [.5, .33, .67]) {
        const x = a.x + (b.x - a.x) * f, y = a.y + (b.y - a.y) * f;
        yield [a, { x, y: a.y }, { x, y: b.y }, b];
        yield [a, { x: a.x, y }, { x: b.x, y }, b];
      }
      // A short fan-out separates the cross-band link from the straight
      // links of the adjacent rows. Keep captions clear of the middle span.
      if (fanOut) for (const f of [.5, .36, .64, .7, .3]) {
        const x = a.x + (b.x - a.x) * f, y = a.y + (b.y - a.y) * f;
        const sx = Math.sign(b.x - a.x), sy = Math.sign(b.y - a.y);
        const x1 = a.x + sx * (sy > 0 ? 84 : 46), x2 = b.x - sx * (sy < 0 ? 84 : 46);
        const y1 = a.y + sy * 45, y2 = b.y - sy * 45;
        if (Math.abs(b.x - a.x) > 110 && Math.abs(b.y - a.y) > 120) {
          yield [a, { x: x1, y: a.y + sy * 26 }, { x: x1, y }, { x: x2, y }, { x: x2, y: b.y - sy * 26 }, b];
          yield [a, { x: a.x + sx * 30, y: y1 }, { x: a.x + sx * 30, y }, { x: b.x - sx * 30, y }, { x: b.x - sx * 30, y: y2 }, b];
        }
        if (Math.abs(b.y - a.y) > 110 && Math.abs(b.x - a.x) > 120)
          yield [a, { x: a.x + sx * 25, y: y1 }, { x, y: y1 }, { x, y: y2 }, { x: b.x - sx * 25, y: y2 }, b];
      }
      yield [a, { x: b.x, y: a.y }, b];
      yield [a, { x: a.x, y: b.y }, b];
    }
    for (const sign of [-1, 1]) {
      if (a.x !== b.x) {
        const y = outer.y + sign * (outer.h / 2 + step);
        yield [a, { x: a.x, y }, { x: b.x, y }, b];
      }
      if (a.y !== b.y) {
        const x = outer.x + sign * (outer.w / 2 + step);
        yield [a, { x, y: a.y }, { x, y: b.y }, b];
      }
    }
  }

  // Layer the graph in input order. Back edges may return to an earlier
  // layer, but must never keep a cyclic model from finishing layout.
  function layers(model) {
    const { participants, links, type } = model;
    const next = new Map(participants.map(p => [p.id, []]));
    const degree = new Map(participants.map(p => [p.id, 0]));
    for (const edge of links) {
      if (type === diagramTypes.useCase && (edge.type === 'association' ||
          model.items.get(edge.source).type === 'actor')) continue;
      next.get(edge.source).push(edge.target);
      degree.set(edge.target, degree.get(edge.target) + 1);
    }
    const rank = new Map(participants.map(p => [p.id, 0]));
    const pending = new Set(next.keys());
    while (pending.size) {
      const ready = [...pending].filter(id => !degree.get(id));
      if (!ready.length) ready.push(pending.values().next().value);
      for (const id of ready) {
        pending.delete(id);
        for (const dst of next.get(id)) {
          if (!pending.has(dst)) continue;
          rank.set(dst, Math.max(rank.get(dst), rank.get(id) + 1));
          degree.set(dst, degree.get(dst) - 1);
        }
      }
    }
    const bands = [];
    for (const p of participants) {
      const i = rank.get(p.id) + (p.type === 'use-case' ? 1 : 0);
      (bands[i] ||= []).push(p);
    }
    return bands.filter(Boolean);
  }

  // Measure each symbol and its compartments before positioning neighbours.
  function measureNode(item, compact = false) {
    const caption = wrap(item.name || '', compact && item.type === 'use-case' ? 98 : 166, true);
    let w = Math.max(126, caption.w + 30), h = caption.h + 32, shape = 'rectangle';
    const rows = [], rules = [];
    let title = caption;
    switch (item.type) {
      case 'actor':
        w = 66; h = 66;
        break;
      case 'use-case':
        shape = 'ellipse';
        w = compact ? Math.max(136, caption.w * 1.25 + 18) : Math.max(170, caption.w * 1.35 + 20);
        h = Math.max(74, caption.h * 1.45 + 26);
        break;
      case 'class': case associationClass:
        title = wrap([item.stereotype && '«' + item.stereotype + '»', item.namePlacement !== 'path' && item.name]
          .filter(Boolean).join('\n'), 216, true);
        w = Math.max(172, title.w + 34);
        h = title.h + 24;
        for (const group of [item.attributes, item.operations]) {
          rules.push(h);
          h += 12;
          for (const member of group) {
            const row = wrap(member.label, 240);
            w = Math.max(w, row.w + 32);
            rows.push({ ...row, item: member, offset: h + row.h / 2 - 3 });
            h += row.h + 6;
          }
        }
        break;
      case 'action':
        shape = 'roundrectangle';
        break;
      case 'initial': case 'final':
        shape = 'ellipse'; w = h = 30;
        break;
      case 'decision': case 'merge':
        shape = 'diamond';
        w = item.name ? Math.max(104, caption.w * 1.9 + 28) : 46;
        h = item.name ? caption.h * 2 + 38 : 46;
        break;
      case 'fork': case 'join':
        w = 152; h = 8;
        break;
      case 'component':
        w += 40; h += 10;
        break;
      case 'artifact': case 'interface':
        title = wrap('«' + item.type + '»\n' + item.name, 182, true);
        w = Math.max(142, title.w + 32); h = title.h + 28;
        break;
      case 'node':
        w += 24; h += 22;
        break;
    }
    return { item, w, h, shape, title, rows, rules };
  }

  function placeNode(scene, measured, x, y) {
    const { item, w, h, title, rows, rules } = measured;
    const node = { ...measured, x, y, key: 'p' + scene.nodes.size };
    const caption = { ...title, item, x, y, node };
    if (item.type === 'actor') caption.y += (scene.vertical ? -1 : 1) * (h / 2 + 10 + title.h / 2);
    if (['initial', 'final', 'fork', 'join'].includes(item.type)) caption.x += w / 2 + 10 + title.w / 2;
    if (item.type === 'class' || item.type === associationClass) caption.y = y - h / 2 + rules[0] / 2;
    if (item.type === 'component') caption.x -= 17;
    if (item.type === 'node') { caption.x -= 6; caption.y += 6; }
    node.footprint = item.name ? bounds([node, caption]) : box(x, y, w, h);
    scene.nodes.set(item.id, node);
    scene.labels.set(item.id, caption);
    for (const row of rows) {
      scene.labels.set(row.item.id, { ...row, x, y: y - h / 2 + row.offset, w: w - 6, h: row.h + 6 });
    }
  }

  const stereotypes = { include: '«include»', extend: '«extend»', deploy: '«deploy»' };
  function relationText(item) {
    if (item.type === associationClass) return item.namePlacement === 'box' ? '' : item.name;
    return [stereotypes[item.type], item.guard ? '[' + item.guard + ']' : item.label].filter(Boolean).join('\n');
  }

  function layoutGraph(model, width) {
    const compact = width < 720, goals = model.type === diagramTypes.useCase;
    const vertical = model.type === diagramTypes.activity || compact;
    const scene = { nodes: new Map(), edges: [], labels: new Map(), vertical };
    // Association class boxes take their position from their own routed
    // path. Ordinary classes still use the same layered layout.
    const bands = layers(model).map(band => band.filter(item => item.type !== associationClass)
      .map(item => measureNode(item, compact))).filter(band => band.length);
    const labels = model.links.map(link => wrap(relationText(link), 132));
    let gap = vertical ? Math.max(goals ? 110 : 68, ...labels.map(c => c.h + 32)) : Math.max(108, ...labels.map(c => c.w + 64));
    const pending = model.links.filter(item => item.type === associationClass);
    for (const item of pending) {
      const sizes = [item.sourceMultiplicity, relationText(item), item.targetMultiplicity]
        .map(value => wrap(value || '', 132));
      gap = Math.max(gap, 108 + sizes.reduce((sum, c) => sum + (vertical ? c.h : c.w), 0));
    }
    const crossGap = compact ? 24 : vertical ? Math.max(58, ...labels.map(c => c.w + 22)) : 68;
    let start = 0;
    for (const band of bands) {
      const depth = Math.max(...band.map(n => vertical ? n.h : n.item.type === 'actor' ? Math.max(n.w, n.title.w) : n.w));
      const spans = band.map(n => vertical ? Math.max(n.w, n.title.w) : n.h + (n.item.type === 'actor' ? n.title.h + 10 : 0));
      let offset = -(spans.reduce((a, b) => a + b, 0) + (band.length - 1) * crossGap) / 2;
      for (const [i, node] of band.entries()) {
        const along = start + depth / 2, across = offset + spans[i] / 2;
        placeNode(scene, node, vertical ? across : along, vertical ? along : across);
        offset += spans[i] + crossGap;
      }
      start += depth + gap;
    }
    const occupied = [...scene.nodes.values()].map(n => n.footprint), paths = [];
    // A line may leave its own symbol, but it must clear an external caption.
    for (const n of scene.nodes.values()) {
      if (n.item.name && (n.footprint.w > n.w || n.footprint.h > n.h))
        occupied.push(scene.labels.get(n.item.id));
    }
    // A box can itself be an end. Only route it once both ends have
    // positions. Cyclic placement dependencies have no starting route.
    while (pending.length) {
      const i = pending.findIndex(item => scene.nodes.has(item.source) && scene.nodes.has(item.target));
      const item = pending[i < 0 ? 0 : i];
      const path = 'classes[' + model.participants.indexOf(item) + ']';
      if (i < 0) fail('NO_SPACE', path, item.id, item.source, item.target);
      routeRelation(scene, item, occupied, paths, path);
      pending.splice(i, 1);
    }
    for (const item of model.links) {
      if (item.type !== associationClass) routeRelation(scene, item, occupied, paths);
    }
    if (model.subject) {
      // On a narrow host actors approach from above. Leave that side of
      // the frame clear and put the title below all internal relationships.
      const cases = [...scene.nodes.values()].filter(n => n.item.type === 'use-case');
      const inside = scene.edges.filter(e => e.points[0].item.type === 'use-case' && e.points.at(-1).item.type === 'use-case');
      const b = bounds([...cases, ...inside.flatMap(e => [...e.cells, ...e.sections])]);
      const title = wrap(model.subject.name, b.w, true), side = vertical ? 1 : -1;
      scene.boundary = box(b.x, b.y + side * (title.h + 16) / 2, b.w + (compact ? 26 : 66), b.h + title.h + 76);
      scene.boundary.item = model.subject;
      const label = { ...title, item: model.subject, x: b.x, y: b.y + side * (b.h / 2 + title.h / 2 + 23) };
      scene.labels.set(model.subject.id, label);
      occupied.push(scene.boundary);
    }
    scene.extent = bounds([...occupied, ...paths]);
    return scene;
  }

  // Clip only for planning text and hit regions. Cytoscape clips the visible
  // stroke and its arrowheads to the same node shape.
  function port(node, toward) {
    const dx = toward.x - node.x, dy = toward.y - node.y;
    const x = Math.abs(dx) * 2 / node.w, y = Math.abs(dy) * 2 / node.h;
    const scale = node.shape === 'ellipse' ? Math.hypot(x, y) :
                  node.shape === 'diamond' ? x + y : Math.max(x, y);
    return { x: node.x + dx / scale, y: node.y + dy / scale };
  }

  // Join the interior of a clipped segment to the near side of the
  // compartment box. The label anchor need not be on the stroke.
  function placeAttachment(measured, visible, sections, obstacles) {
    const { w, h } = measured;
    for (const length of [72, 124]) {
      for (let i = 1; i < visible.length; i++) {
        const a = visible[i - 1], b = visible[i], dx = b.x - a.x, dy = b.y - a.y;
        const horizontal = Math.abs(dx) >= Math.abs(dy);
        for (const f of [.5, .35, .65]) {
          if (Math.hypot(dx, dy) * Math.min(f, 1 - f) < 24) continue;
          const join = { x: a.x + dx * f, y: a.y + dy * f };
          for (const side of [1, -1]) {
            const x = join.x + (horizontal ? 0 : side * (length + w / 2));
            const y = join.y + (horizontal ? side * (length + h / 2) : 0);
            const rect = box(x, y, w, h);
            const end = port(rect, join), stem = segment(join, end);
            if (obstacles.some(o => intersects(o, rect, 12) || intersects(o, stem, 6))) continue;
            // The box must also clear its own path, and the dashed line
            // must meet just the chosen segment of that path.
            if (sections.some((s, j) => intersects(s, rect, 8) ||
              (j !== i - 1 && intersects(s, stem, 4)))) continue;
            return { x, y, join, end, stem, length };
          }
        }
      }
    }
    return null;
  }

  function routeRelation(scene, item, occupied, paths, inputPath) {
    const a = scene.nodes.get(item.source), b = scene.nodes.get(item.target);
    const measured = item.type === associationClass && measureNode(item);
    const label = relationText(item), title = label && wrap(label, 132);
    const outer = bounds([...occupied, ...paths]);
    const candidates = [[a, b]];
    // Separate parallel and reverse relations without merging their IDs.
    for (const sign of [-1, 1]) {
      const mid = segment(a, b);
      if (a.x === b.x) mid.x += sign * (Math.max(a.w, b.w) / 2 + 54);
      else mid.y += sign * (Math.max(a.h, b.h) / 2 + 54);
      candidates.push([a, mid, b]);
    }
    let best;
    for (const path of [...candidates, ...routes(a, b, outer, 76, false)]) {
      const visible = [port(a, path[1]), ...path.slice(1, -1), port(b, path.at(-2))];
      const sections = visible.slice(1).map((q, i) => segment(visible[i], q));
      if (sections.some((s, i) => occupied.some(o => {
        if ((o === a.footprint && !i) || (o === b.footprint && i === sections.length - 1)) return false;
        return intersects(o, s, 6);
      }))) continue;
      let score = (sections.length - 1) * 70;
      for (const s of sections) {
        score += Math.hypot(s.w, s.h);
        for (const other of paths) {
          if (intersects(s, other, 2)) score += (!s.w && !other.w || !s.h && !other.h) ? 900 : 48;
        }
      }
      if (best && score >= best.score) continue;
      const cells = [];
      function place(t, from, to, end) {
        const dist = Math.hypot(to.x - from.x, to.y - from.y);
        const dx = (to.x - from.x) / dist, dy = (to.y - from.y) / dist;
        const w = t.w + 8, h = t.h + 4;
        const space = (Math.abs(dy) * w + Math.abs(dx) * h) / 2 + 6;
        for (const fraction of (end ? [0] : [.5, .36, .64])) {
          const along = end ? 18 + (Math.abs(dx) * w + Math.abs(dy) * h) / 2 : dist * fraction;
          for (const side of [-1, 1]) {
            const cell = { ...t, item, w, h, x: from.x + dx * along - side * dy * space,
                           y: from.y + dy * along + side * dx * space };
            if (![...occupied, ...cells, ...paths].some(o => intersects(o, cell, 3))) {
              cells.push(cell);
              return true;
            }
          }
        }
        return false;
      }
      if (item.sourceMultiplicity && !place(wrap(item.sourceMultiplicity, 70), visible[0], visible[1], true)) continue;
      if (item.targetMultiplicity && !place(wrap(item.targetMultiplicity, 70), visible.at(-1), visible.at(-2), true)) continue;
      const longest = sections.map((s, i) => ({ i, size: Math.hypot(s.w, s.h) })).sort((a, b) => b.size - a.size);
      if (title && !longest.some(({ i }) => place(title, visible[i], visible[i + 1], false))) continue;
      const attachment = measured && placeAttachment(measured, visible, sections, [...occupied, ...cells, ...paths]);
      if (measured && !attachment) continue;
      if (attachment) score += attachment.length;
      if (best && score >= best.score) continue;
      const anchor = cells.at(-1) || sections[longest[0].i];
      best = { score, points: path, visible, sections, anchor, cells, item, attachment, key: 'l' + scene.edges.length };
    }
    if (!best) fail('NO_SPACE', inputPath || (item.type === 'flow' ? 'flows' : 'relationships'), item.id, a.item.id, b.item.id);
    if (best.attachment) {
      const { x, y, stem } = best.attachment;
      placeNode(scene, measured, x, y);
      occupied.push(scene.nodes.get(item.id).footprint, stem);
    }
    scene.edges.push(best);
    paths.push(...best.sections);
    occupied.push(...best.cells);
  }

  function layoutSequence(model) {
    const scene = { nodes: new Map(), edges: [], labels: new Map(), timeline: [], frames: [] };
    const heads = model.participants.map(item => measureNode(item));
    const rows = model.messages.map(item => ({
      item, ...wrap((item.number ? item.number + ': ' : '') + item.label, 190)
    }));
    const spacing = Math.max(190, ...heads.map(head => head.w + 42), ...rows.map(row => row.w + 60));
    const height = Math.max(...heads.map(head => head.h));
    heads.forEach((head, i) => placeNode(scene, { ...head, h: height }, i * spacing, height / 2));
    // Span all lifelines, leaving room for the operator tab and rightmost self-calls.
    const left = -76, right = Math.max(230, (heads.length - 1) * spacing + 54);
    let y = height + 20;
    for (const row of rows) {
      const { item, w, h } = row;
      const x1 = scene.nodes.get(item.from).x, x2 = scene.nodes.get(item.to).x;
      const self = x1 === x2, turn = self ? x1 + 48 : x2;
      const scope = model.guards.get(item.id);
      if (scope?.first) scene.frames.push({ operator: scope.operator, left, right, top: y, guards: [] });
      if (scope?.startsOperand) {
        const cell = wrap('[' + scope.guard + ']', right - 32);
        scene.frames.at(-1).guards.push({ ...cell, x: 14, y: y + 8 + cell.h / 2, top: y });
        y += cell.h + 22;
      }
      const label = { ...row, x: self ? x1 + w / 2 + 14 : (x1 + x2) / 2, y: y + h / 2 };
      scene.labels.set(item.id, label);
      y += h + 12;
      const sections = [segment({ x: x1, y }, { x: turn, y })];
      if (self) sections.push(box(turn, y + 14, 0, 28), box(x1 + 24, y + 28, 48, 0));
      scene.timeline.push({ item, x1, x2, turn, y, sections });
      y += self ? 56 : 30;
      if (scope) {
        const frame = scene.frames.at(-1);
        frame.right = Math.max(frame.right, turn + 16, label.x + w / 2 + 16);
        if (scope.last) {
          frame.bottom = y - 10;
          y += 14;
        }
      }
    }
    scene.bottom = y + 32;
    const shapes = [...scene.labels.values(), ...scene.nodes.values(), ...scene.timeline.flatMap(r => r.sections)];
    for (const f of scene.frames) shapes.push(segment({ x: f.left, y: f.top }, { x: f.right, y: f.bottom }));
    for (const n of scene.nodes.values()) {
      shapes.push(box(n.x, scene.bottom, 0, 0));
      scene.timeline.push({ item: n.item, sections: [box(n.x, (height + scene.bottom) / 2, 0, scene.bottom - height)] });
    }
    scene.extent = bounds(shapes);
    return scene;
  }

  function layout(model, width, linear = false) {
    if (model.type === diagramTypes.sequence) return layoutSequence(model);
    if (model.type !== diagramTypes.collaboration) return layoutGraph(model, width);
    const { participants, links, messages, notes } = model;
    const nodes = new Map(), edges = [], labels = new Map(), occupied = [], paths = [];
    const groups = links.map(link => {
      const rows = messages.filter(m => m.link === link.id).map(m => ({
        item: m, ...wrap(m.number + ': ' + m.label, 172)
      }));
      return { link, rows, w: Math.max(0, ...rows.map(r => r.w + 48)), h: rows.reduce((h, r) => h + r.h + 10, 0) };
    });
    const byRole = roles.map(role => participants.filter(p => p.type === role)).filter(b => b.length);
    const bands = linear ? byRole.flat().map(p => [p]) : byRole;
    const branching = bands.some(b => b.length > 1);
    const spacing = Math.max(245, ...groups.map(g => g.w + (branching ? 184 : 100)));
    const vertical = width < Math.min(880, spacing * (bands.length - 1) + 160);
    const captions = participants.map(p => wrap(p.type === 'actor' ? ': ' + p.name : (p.name || '') + ' : ' + p.className, 166));
    const depth = Math.max(146, ...groups.map(g => g.h + (branching ? 120 : 86)), ...captions.map(t => t.h + 115));
    const fixedFirst = participants.slice().sort((a, b) => Number(!!b.position) - Number(!!a.position));
    for (const p of fixedFirst) {
      const i = participants.indexOf(p), band = bands.findIndex(b => b.includes(p));
      const offset = bands[band].indexOf(p) - (bands[band].length - 1) / 2;
      const caption = captions[i];
      let { x, y } = p.position || (vertical ? { x: offset * spacing, y: band * depth } : { x: band * spacing, y: offset * depth });
      for (;;) {
        const label = vertical ? box(x + 44 + caption.w / 2, y, caption.w, caption.h) :
                             box(x, y + 41 + caption.h / 2, caption.w, caption.h);
        const node = box(x, y, 66, 66), footprint = bounds([node, label]);
        const clash = [...nodes.values()].find(n => intersects(footprint, n.footprint, 12));
        if (!clash) {
          nodes.set(p.id, { ...node, item: p, key: 'p' + i, footprint });
          labels.set(p.id, { ...caption, ...label, item: p });
          occupied.push(nodes.get(p.id), label);
          break;
        }
        if (p.position) fail('CONFLICT', 'participants[' + i + '].position', p.id, clash.item.id);
        if (vertical) x += spacing; else y += depth;
      }
    }

    for (const { link, rows, w, h } of groups) {
      const a = nodes.get(link.source), b = nodes.get(link.target);
      let best;
      const outer = bounds([...occupied, ...paths]);
      for (const points of routes(a, b, outer, Math.max(w, h, 80) + 48)) {
        const sections = points.slice(1).map((q, i) => segment(points[i], q));
        if (sections.some((s, j) => occupied.some(o => {
          if ((o === a && j === 0) || (o === b && j === sections.length - 1)) return false;
          return intersects(o, s, 5);
        }))) continue;
        let cost = sections.length * 35;
        for (const s of sections) {
          cost += s.w + s.h;
          for (const path of paths) if (intersects(path, s, 2)) {
            const overlap = (path.h === 0 && s.h === 0) || (path.w === 0 && s.w === 0);
            cost += overlap ? 600 : 75;
          }
        }
        // Only the direction of travel changes. Row order always comes from the caller.
        for (const [i, s] of sections.entries()) {
          if (s.h && s.w) continue; // reserve diagonal stubs for the ends of the route
          const down = s.h > 0, dir = Math.sign(down ? points[i + 1].y - points[i].y : points[i + 1].x - points[i].x);
          if (down && s.h < h || !down && s.w < w) continue;
          for (const side of [0, 1, -1]) {
            const split = side === 0 ? Math.ceil(rows.length / 2) : side === 1 ? 0 : rows.length;
            const top = rows.slice(0, split).reduce((sum, r) => sum + r.h + 10, 0);
            let y = s.y - (down ? h / 2 : top + 6);
            const cells = rows.map((r, j) => {
              if (!down && j === split) y += 12;
              const x = down ? s.x + (side || 1) * (w / 2 + 8) : s.x;
              const cell = { ...r, x, y: y + (r.h + 10) / 2, w: down ? w : r.w + 48, h: r.h + 8, down,
                          dir: r.item.from === a.item.id ? dir : -dir };
              y += r.h + 10;
              return cell;
            });
            if (cells.some(c => [...occupied, ...paths, ...sections].some(o => intersects(c, o, 3)))) continue;
            const score = cost + Math.abs(side) * 5 - Math.min(30, (s.w + s.h) / 10);
            if (!best || score < best.score) best = { points, sections, cells, score, anchor: s };
          }
        }
      }
      // Keep the fixed centers. A single row or column gives difficult links
      // clear outer tracks when several objects share a role.
      if (!best && branching) return layout(model, width, true);
      if (!best) fail('NO_SPACE', 'links', link.id, a.item.id, b.item.id);
      edges.push({ ...best, item: link, key: 'l' + edges.length });
      paths.push(...best.sections);
      for (const cell of best.cells) { labels.set(cell.item.id, cell); occupied.push(cell); }
    }
    for (const note of notes) {
      const target = nodes.get(note.target) || labels.get(note.target) || edges.find(e => e.item.id === note.target).anchor;
      const t = wrap(note.text, 170), w = t.w + 34, h = t.h + 28;
      let cell;
      // Prefer an unobstructed short leader. A note on a link starts at its midpoint.
      for (let gap = 55; !cell; gap += 44) {
        for (const [dx, dy] of [[0, -1], [0, 1], [1, 0], [-1, 0]]) {
          const x = target.x + dx * (w / 2 + gap), y = target.y + dy * (h / 2 + gap);
          const b = box(x, y, w, h);
          const leader = segment(target, b);
          if (![...occupied, ...paths].some(o => intersects(o, b, 10)) &&
              (gap > 300 || !occupied.some(o => o !== target && intersects(o, leader, 3)))) {
            cell = { ...b, ...t, w, h, item: note, dx, dy, target };
            break;
          }
        }
      }
      labels.set(note.id, cell); occupied.push(cell);
    }
    return { nodes, edges, labels, extent: bounds([...occupied, ...paths]) };
  }

  const art = {
    actor: '<circle cy="-21" r="8"/><path d="M0 -13V8L-15 29 M0 8L15 29 M-17 -4H17"/>',
    boundary: '<circle cx="7" r="21"/><path d="M-29 -23V23 M-29 0H-14"/>',
    control: '<circle cy="2" r="21"/><path d="M10 -27L0 -19L9 -10"/>',
    entity: '<circle r="21"/><path d="M-28 21H28"/>'
  };
  const symbol = (role, stroke) => 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" width="132" height="132" viewBox="-33 -33 66 66">' +
    '<g stroke="' + stroke + '" stroke-width="2.6" stroke-linecap="round" fill="none">' + art[role] + '</g></svg>');
  function graphElements(scene, icons) {
    const nodes = [...scene.nodes.values()].map(n => ({
      data: { id: n.key, w: n.w, h: n.h, shape: n.shape || 'rectangle',
              ...(!n.shape || n.item.type === 'actor' ? { icon: icons[n.item.type] } : {}) },
      position: { x: n.x, y: n.y }
    }));
    const edges = scene.edges.map(({ points, key, item }) => {
      const a = points[0], b = points[points.length - 1], dx = b.x - a.x, dy = b.y - a.y, length = Math.hypot(dx, dy);
      // Cytoscape segment controls use fractions along and distances normal to the center line.
      const bends = points.slice(1, -1);
      const data = { id: key, source: a.key, target: b.key };
      if (bends.length) Object.assign(data, {
        weights: bends.map(p => ((p.x - a.x) * dx + (p.y - a.y) * dy) / (length * length)),
        distances: bends.map(p => ((p.y - a.y) * dx - (p.x - a.x) * dy) / length)
      });
      return { data, classes: edgeStyle[item.type] || '' };
    });
    return [...nodes, ...edges];
  }

  function svg(parent, tag, attrs) {
    const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [name, value] of Object.entries(attrs)) el.setAttribute(name, value);
    parent.append(el);
    return el;
  }
  const edgeStyle = {
    include: 'dashed open', extend: 'dashed open', dependency: 'dashed open', deploy: 'dashed open',
    generalization: 'triangle', realization: 'dashed triangle', aggregation: 'diamond hollow',
    composition: 'diamond', flow: 'open'
  };

  function drawSymbol(g, node, bottom) {
    const { w, h, item, rules } = node, left = -w / 2, top = -h / 2;
    const line = d => svg(g, 'path', { d, stroke: 'currentColor', 'stroke-width': 1.7, fill: 'none' });
    const frame = { stroke: 'currentColor', 'stroke-width': 1.8, fill: 'var(--bmu-panel)' };
    const rect = { x: left, y: top, width: w, height: h };
    switch (item.type) {
      case 'actor': break; // bundled symbol on the graph node
      case 'use-case':
        svg(g, 'ellipse', { rx: w / 2, ry: h / 2, ...frame });
        break;
      case 'initial': case 'final':
        if (item.type === 'final') svg(g, 'circle', { r: 15, ...frame });
        svg(g, 'circle', { r: item.type === 'final' ? 10 : 14, fill: 'currentColor' });
        break;
      case 'decision': case 'merge':
        svg(g, 'path', { d: `M0 ${top}L${-left} 0 0 ${-top} ${left} 0Z`, ...frame });
        break;
      case 'fork': case 'join':
        svg(g, 'rect', { ...rect, fill: 'currentColor' });
        break;
      case 'node':
        svg(g, 'path', { d: `M${left} ${top + 12}l12 -12h${w - 12}v${h - 12}l-12 12H${left}Z`, ...frame });
        line(`M${left} ${top + 12}h${w - 12}v${h - 12}M${-left - 12} ${top + 12}l12 -12`);
        break;
      default:
        svg(g, 'rect', { ...rect, ...frame, rx: item.type === 'action' ? 16 : 0 });
        for (const y of rules) line(`M${left} ${top + y}h${w}`);
        if (item.type === 'component') {
          const x = -left - 30;
          line(`M${x} -12h18v24h-18Z`);
          for (const y of [-9, 3]) svg(g, 'rect', { x: x - 5, y, width: 10, height: 6, ...frame });
        }
        if (item.type === 'lifeline')
          svg(g, 'line', { y1: h / 2, y2: bottom - node.y, stroke: 'currentColor', 'stroke-dasharray': '6 5' });
    }
  }

  function drawText(g, cell, x = 0, y = 0, start = false) {
    const t = svg(g, 'text', { fill: 'currentColor', 'text-anchor': start ? 'start' : 'middle' });
    if (cell.bold) t.setAttribute('class', 'bmu-caption');
    cell.lines.forEach((str, i) => {
      svg(t, 'tspan', { x, y: y + 5 + (i - (cell.lines.length - 1) / 2) * lineHeight }).textContent = str;
    });
    return t;
  }

  function drawSequenceArrow(g, row) {
    const { x1, x2, turn, y, item } = row;
    const self = x1 === x2;
    const tail = self ? 'v28H' + x2 : '';
    svg(g, 'path', { d: `M${x1} ${y}H${turn}${tail}`, stroke: 'currentColor', fill: 'none',
      'stroke-width': 1.8, 'stroke-dasharray': item.kind === 'reply' ? '6 4' : 'none' });
    const filled = item.kind === 'call';
    svg(g, 'path', { d: 'M-11 -5L0 0L-11 5' + (filled ? 'Z' : ''), stroke: 'currentColor',
      fill: filled ? 'currentColor' : 'none', 'stroke-width': 1.8,
      transform: `translate(${x2} ${y + (self ? 28 : 0)}) scale(${x2 > x1 ? 1 : -1} 1)` });
  }

  function drawFragment(layer, { operator, left, right, top, bottom, guards }) {
    const g = svg(layer, 'g', { 'data-fragment': operator, class: 'bmu-fragment' });
    svg(g, 'rect', { x: left, y: top, width: right - left, height: bottom - top, fill: 'none',
      stroke: 'currentColor', 'stroke-width': 1.5 });
    svg(g, 'path', { d: `M${left} ${top}h62v20l-11 11h-51Z`, fill: 'var(--bmu-charcoal)', stroke: 'currentColor' });
    drawText(g, { lines: [operator] }, left + 28, top + 16);
    for (const guard of guards) {
      if (guard.top !== top) svg(g, 'line', { x1: left, x2: right, y1: guard.top, y2: guard.top,
        stroke: 'currentColor', 'stroke-dasharray': '8 5' });
      svg(g, 'rect', { x: guard.x - 4, y: guard.y - guard.h / 2, width: guard.w, height: guard.h, fill: 'var(--bmu-midnight)' });
      drawText(g, guard, guard.x, guard.y, true);
    }
  }

  function annotateProjection(layer, scene) {
    // One occurrence may own several groups with different transforms.
    const marks = [];
    function group(item, x = 0, y = 0) {
      const g = svg(layer, 'g', { transform: `translate(${x} ${y})`, 'data-kind': item.type });
      marks.push([item.id, g]);
      return g;
    }
    for (const edge of scene.edges) {
      const g = group(edge.item);
      if (edge.attachment) {
        const { join, end } = edge.attachment;
        svg(g, 'line', { x1: join.x, y1: join.y, x2: end.x, y2: end.y,
          stroke: 'currentColor', 'stroke-dasharray': '6 4', 'stroke-width': 1.7 });
      }
      for (const cell of edge.cells) drawText(g, cell, cell.x, cell.y);
    }
    for (const cell of scene.labels.values()) {
      const { node, item, x, y } = cell;
      if (node) {
        const g = group(item, node.x, node.y);
        g.classList.add('bmu-symbol');
        drawSymbol(g, node, scene.bottom);
        if (item.name && cell.lines.some(Boolean)) {
          const t = drawText(g, cell, x - node.x, y - node.y);
          if (item.type === 'lifeline') t.setAttribute('text-decoration', 'underline');
        }
      } else if (item.type === 'subject') {
        const g = group(item), b = scene.boundary;
        g.classList.add('bmu-symbol');
        svg(g, 'rect', { x: b.x - b.w / 2, y: b.y - b.h / 2, width: b.w, height: b.h,
          stroke: 'currentColor', 'stroke-width': 1.6, fill: 'none' });
        drawText(g, cell, x, y);
      } else if (item.type !== 'message') {
        const g = group(item, x, y);
        if (item.owner) {
          svg(g, 'rect', { x: -cell.w / 2, y: -cell.h / 2, width: cell.w, height: cell.h, class: 'bmu-member' });
          drawText(g, cell, 10 - cell.w / 2, 0, true);
        } else drawText(g, cell);
      }
    }
    for (const frame of scene.frames || []) drawFragment(layer, frame);
    for (const row of scene.timeline || []) {
      if (row.item.type !== 'message') continue;
      const cell = scene.labels.get(row.item.id), g = group(row.item);
      drawSequenceArrow(g, row);
      svg(g, 'rect', { x: cell.x - cell.w / 2, y: cell.y - cell.h / 2, width: cell.w, height: cell.h, fill: 'var(--bmu-midnight)' });
      drawText(g, cell, cell.x, cell.y);
    }
    return marks;
  }

  function annotate(layer, scene) {
    const marks = new Map();
    for (const c of scene.labels.values()) {
      const { item, x, y, w, h } = c;
      const g = svg(layer, 'g', { transform: 'translate(' + x + ' ' + y + ')', 'data-kind': item.type });
      marks.set(item.id, g);
      const start = -w / 2, top = -h / 2;
      let textX = 0;
      if (item.type === 'note') {
        const { target, dx, dy } = c;
        const r = target.item?.type === 'message' ? Math.abs(dy) * target.h / 2 + Math.abs(dx) * target.w / 2 :
                scene.nodes.has(item.target) ? 34 : 0;
        svg(g, 'line', { x1: target.x - x + dx * r, y1: target.y - y + dy * r, x2: 0, y2: 0,
                      stroke: 'currentColor', 'stroke-dasharray': '5 4', 'stroke-width': 1.5 });
        svg(g, 'path', { d: `M${start} ${top}h${w - 13}l13 13v${h - 13}h-${w}Z M${w / 2 - 13} ${top}v13h13`,
                      fill: 'var(--bmu-panel)', stroke: 'currentColor', 'stroke-width': 1.6 });
      } else if (item.type === 'message') {
        const angle = (c.down ? 90 : 0) + (c.dir < 0 ? 180 : 0);
        svg(g, 'path', { d: c.down ? 'M-9 0H9 M4 -4L9 0L4 4' : 'M-15 0H15 M8 -5L15 0L8 5',
          transform: `translate(${start + 20} 0) rotate(${angle})`, stroke: 'currentColor',
          'stroke-width': 2, 'stroke-linecap': 'round', fill: 'none' });
        textX = start + 43;
      }
      const t = drawText(g, c, textX, 0, !!textX);
      if (roles.includes(item.type)) t.setAttribute('text-decoration', 'underline');
    }
    return marks;
  }

  const hosts = new WeakSet();
  let serial = 0;
  // The pending keyboard choice belongs to the model, independent of its geometry.
  function navigation(model, selected) {
    const entries = [...model.items.values()];
    let cursor = Math.max(0, entries.findIndex(e => e.id === selected));
    return {
      entries,
      get index() { return cursor; },
      get activeId() { return entries[cursor].id; },
      focus(id) { cursor = entries.findIndex(e => e.id === id); },
      move(delta) { cursor = (cursor + delta + entries.length) % entries.length; }
    };
  }

  function render(target, input) {
    let host = target;
    if (typeof target === 'string') {
      let matches;
      try { matches = document.querySelectorAll(target); } catch { fail('INVALID_CONTAINER', 'host'); }
      host = matches.length === 1 ? matches[0] : null;
    }
    if (!(host instanceof HTMLElement) || !host.isConnected || hosts.has(host) ||
        !host.clientWidth || !host.clientHeight || host.children.length || host.textContent.trim())
      fail('INVALID_CONTAINER', 'host');
    if (engine?.version !== '3.34.3') fail('ENGINE', 'cytoscape');
    let model = read(input), scene = layout(model, host.clientWidth);
    const prefix = 'bmuml-' + (++serial) + '-', listeners = new Set();
    function html(tag, parent, cls) {
      const el = document.createElement(tag);
      el.className = cls;
      parent.append(el);
      return el;
    }
    const root = html('section', host, 'bmu-view');
    const bar = html('div', root, 'bmu-bar'), heading = html('strong', bar, 'bmu-title');
    const stage = html('div', root, 'bmu-stage');
    const graph = html('div', stage, 'bmu-graph');
    graph.setAttribute('aria-hidden', 'true');
    const overlay = svg(stage, 'svg', { width: '100%', height: '100%', 'aria-hidden': 'true' });
    const layer = svg(overlay, 'g', {});
    const list = html('div', stage, 'bmu-access');
    const hint = html('span', root, 'bmu-access');
    hint.id = prefix + 'hint'; hint.textContent = en.help;
    stage.setAttribute('aria-describedby', hint.id);
    stage.setAttribute('role', 'listbox');
    stage.tabIndex = 0;
    let selected = null, keys = navigation(model, selected);
    let destroyed = false, marks, focus;
    // Canvas strokes and embedded icons need concrete colours, unlike the SVG overlay.
    const style = getComputedStyle(root);
    const colors = Object.fromEntries(['snow', 'silver', 'orange', 'amber'].map(name =>
      [name, style.getPropertyValue('--bmu-' + name).trim()]));
    const icons = Object.fromEntries(roles.map(role =>
      [role, symbol(role, role === 'actor' ? colors.silver : colors.orange)]));
    const edgeColor = color => ({ 'line-color': color, 'target-arrow-color': color, 'source-arrow-color': color });
    const cy = engine({
      container: graph, elements: [], layout: { name: 'preset', fit: false },
      autoungrabify: true, autounselectify: true, boxSelectionEnabled: false,
      minZoom: 0.01, maxZoom: 4,
      style: [
        { selector: 'node', style: { shape: 'data(shape)', width: 'data(w)', height: 'data(h)', 'background-opacity': 0 } },
        { selector: 'node[icon]', style: { 'background-image': 'data(icon)', 'background-fit': 'contain', 'background-image-smoothing': 'yes' } },
        { selector: 'edge', style: { 'curve-style': 'straight', width: 2, ...edgeColor(colors.snow), 'arrow-scale': 1.25 } },
        { selector: 'edge.dashed', style: { 'line-style': 'dashed' } },
        { selector: 'edge.open', style: { 'target-arrow-shape': 'vee' } },
        { selector: 'edge.triangle', style: { 'target-arrow-shape': 'triangle', 'target-arrow-fill': 'hollow' } },
        { selector: 'edge.diamond', style: { 'source-arrow-shape': 'diamond' } },
        { selector: 'edge.hollow', style: { 'source-arrow-fill': 'hollow' } },
        { selector: 'edge[weights]', style: { 'curve-style': 'segments', 'edge-distances': 'node-position',
          'segment-weights': e => e.data('weights'), 'segment-distances': e => e.data('distances') } },
        { selector: 'edge.context', style: { width: 3, ...edgeColor(colors.orange) } },
        { selector: 'node.context[icon]', style: { 'underlay-color': colors.orange, 'underlay-opacity': 0.2, 'underlay-padding': 3 } },
        { selector: 'node.chosen[icon]', style: { 'border-width': 2, 'border-color': colors.amber } },
        { selector: 'edge.chosen', style: { width: 5, ...edgeColor(colors.amber) } }
      ]
    });
    hosts.add(host);
    function live() { if (destroyed) fail('DESTROYED', 'diagram'); }
    function sync() {
      const { x, y } = cy.pan();
      layer.setAttribute('transform', `translate(${x} ${y}) scale(${cy.zoom()})`);
    }
    cy.on('viewport', sync);
    function frame(readable) {
      live();
      const { x, y, w, h } = scene.extent;
      const scale = Math.min((stage.clientWidth - 36) / w, (stage.clientHeight - 36) / h, 1.35);
      const z = Math.max(readable ? 14 / 15 : cy.minZoom(), scale);
      const anchor = readable && scale < z ? area(selected || keys.entries[0].id) : { x, y };
      const center = (size, mid, length, point) => {
        const start = size / 2 - mid * z;
        if (length * z <= size - 36) return start;
        return Math.max(size - 18 - (mid + length / 2) * z, Math.min(18 - (mid - length / 2) * z, size / 2 - point * z));
      };
      cy.viewport({ zoom: z, pan: { x: center(stage.clientWidth, x, w, anchor.x), y: center(stage.clientHeight, y, h, anchor.y) } });
      sync();
    }
    function zoom(by) {
      live();
      cy.zoom({ level: Math.max(cy.minZoom(), Math.min(cy.maxZoom(), cy.zoom() * by)),
               renderedPosition: { x: stage.clientWidth / 2, y: stage.clientHeight / 2 } });
    }
    function area(id) {
      const node = scene.nodes.get(id);
      if (node) return node.footprint;
      return scene.labels.get(id) || scene.edges.find(e => e.item.id === id).anchor;
    }
    function showCursor(reveal = false) {
      const b = area(keys.activeId);
      stage.setAttribute('aria-activedescendant', prefix + keys.index);
      focus.setAttribute('x', b.x - b.w / 2 - 5); focus.setAttribute('y', b.y - b.h / 2 - 5);
      focus.setAttribute('width', b.w + 10); focus.setAttribute('height', b.h + 10);
      if (!reveal) return;
      const pan = cy.pan(), z = cy.zoom(), x = b.x * z + pan.x, y = b.y * z + pan.y;
      if (x - b.w * z / 2 < 5 || y - b.h * z / 2 < 5 || x + b.w * z / 2 > stage.clientWidth - 5 || y + b.h * z / 2 > stage.clientHeight - 5)
        cy.pan({ x: stage.clientWidth / 2 - b.x * z, y: stage.clientHeight / 2 - b.y * z });
    }
    function highlight() {
      const active = model.items.get(selected), related = new Set();
      if (active?.type === 'note') related.add(active.target);
      if (active?.owner) related.add(active.owner);
      if (scene.timeline) for (const m of model.messages) {
        if ([m.id, m.from, m.to].includes(selected)) {
          related.add(m.id); related.add(m.from); related.add(m.to);
        }
      }
      for (const e of scene.edges) {
        const { id, source, target } = e.item;
        if ([id, source, target].includes(selected) || active?.link === id) {
          for (const p of [id, source, target]) related.add(p);
          if (active.type !== 'message') for (const m of e.cells) related.add(m.item.id);
        }
      }
      for (const el of [...scene.nodes.values(), ...scene.edges]) {
        const id = el.item.id;
        cy.getElementById(el.key).toggleClass('chosen', id === selected).toggleClass('context', related.has(id));
      }
      for (const [id, mark] of marks) {
        mark.classList.toggle('bmu-selected', id === selected);
        mark.classList.toggle('bmu-near', related.has(id));
      }
      keys.entries.forEach((e, i) => list.children[i].setAttribute('aria-selected', String(e.id === selected)));
    }
    function notify() {
      const item = model.items.get(selected);
      for (const listener of [...listeners]) listener(item ? structuredClone(item) : null);
    }
    function select(id) {
      live();
      if (id !== null && !model.items.has(id)) fail('UNKNOWN_ID', 'select', id);
      const changed = selected !== id;
      selected = id;
      if (id !== null) keys.focus(id);
      highlight();
      showCursor(id !== null);
      if (changed) notify();
    }
    function findModel(modelId) {
      live();
      text(modelId, 'modelId');
      return keys.entries.filter(item => item.modelId === modelId).map(item => item.id);
    }
    function selectModel(modelId) {
      const matches = findModel(modelId);
      if (matches.length !== 1) return false;
      select(matches[0]);
      return true;
    }
    function draw() {
      cy.batch(() => { cy.elements().remove(); cy.add(graphElements(scene, icons)); });
      layer.replaceChildren();
      marks = model.type === diagramTypes.collaboration ? annotate(layer, scene) : annotateProjection(layer, scene);
      focus = svg(layer, 'rect', { class: 'bmu-focus', rx: 5 });
      heading.textContent = model.title;
      stage.setAttribute('aria-label', model.title);
      list.replaceChildren();
      keys.entries.forEach((e, i) => {
        const option = html('div', list, '');
        option.id = prefix + i; option.setAttribute('role', 'option');
        const desc = e.type === 'message' ? [e.kind, e.number, e.label].filter(Boolean).join(' ') + `, from ${e.from} to ${e.to}` :
          e.type === 'link' ? e.source + ' ↔ ' + e.target :
          e.type === associationClass ? [e.stereotype, e.name, model.items.get(e.source).name, e.sourceMultiplicity,
            '↔', e.targetMultiplicity, model.items.get(e.target).name].filter(Boolean).join(' ') :
          e.source ? [e.source, e.sourceMultiplicity, e.type === 'association' || e.type === 'communication' ? '↔' : '→',
                      e.targetMultiplicity, e.target, relationText(e)].filter(Boolean).join(' ') :
          [e.owner, ...scene.labels.get(e.id).lines].filter(Boolean).join(' ');
        const scope = model.guards?.get(e.id);
        option.textContent = e.type + ' ' + (scope ? `${scope.operator} [${scope.guard}] ` : '') + desc;
      });
      highlight(); frame(true);
      showCursor(document.activeElement === stage);
    }
    function update(value) {
      live();
      const next = read(value), plan = layout(next, host.clientWidth);
      const prior = model.items.get(selected), replacement = next.items.get(selected);
      const clear = selected !== null && (prior.type !== replacement?.type || prior.modelId !== replacement?.modelId);
      if (clear) selected = null;
      model = next;
      scene = plan;
      keys = navigation(model, selected);
      draw();
      if (clear) notify();
    }
    cy.on('tap', event => {
      const hit = box(event.position.x, event.position.y, 1, 1);
      const label = [...scene.labels.values()].find(c => intersects(c, hit));
      const caption = scene.edges.find(e => e.cells.some(c => intersects(c, hit)));
      const target = [...scene.nodes.values(), ...scene.edges].find(o => o.key === event.target.id?.());
      const tolerance = 5 / cy.zoom();
      const line = (scene.timeline || scene.edges).find(e =>
        (e.attachment && hitsSegment(hit, e.attachment.join, e.attachment.end, tolerance)) ||
        (e.visible ? e.visible.some((p, i) => i && hitsSegment(hit, e.visible[i - 1], p, tolerance)) :
          e.sections.some(s => (!s.w || !s.h) && intersects(s, hit, tolerance))));
      const frame = scene.boundary;
      const border = frame && intersects(frame, hit, tolerance) && !intersects(frame, hit, -tolerance) ? frame : null;
      stage.focus({ preventScroll: true });
      select((label || caption || target || line || border)?.item.id ?? null);
    });
    function keydown(event) {
      if (event.altKey || event.metaKey || event.ctrlKey) return;
      const dir = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key];
      if (dir) {
        if (event.shiftKey) cy.panBy({ x: -48 * dir[0], y: -48 * dir[1] });
        else { keys.move(dir[0] + dir[1]); showCursor(true); }
      } else switch (event.key.toLowerCase()) {
        case 'enter': case ' ': select(keys.activeId); break;
        case 'escape': select(null); break;
        case '+': case '=': zoom(1.25); break;
        case '-': zoom(.8); break;
        case 'f': frame(false); break;
        case 'r': frame(true); break;
        default: return;
      }
      event.preventDefault();
    }
    stage.addEventListener('keydown', keydown);
    for (const [name, caption, action] of [['zoomOut', '−', () => zoom(.8)], ['zoomIn', '+', () => zoom(1.25)],
                                         ['fit', en.fit, () => frame(false)], ['reset', en.reset, () => frame(true)]]) {
      const button = html('button', bar, 'bmu-tool');
      button.type = 'button'; button.textContent = caption; button.title = en[name]; button.setAttribute('aria-label', en[name]);
      button.addEventListener('click', action);
    }
    draw();
    let size = [stage.clientWidth, stage.clientHeight].join();
    const observer = new ResizeObserver(() => {
      if (destroyed || !stage.clientWidth || !stage.clientHeight) return;
      const next = [stage.clientWidth, stage.clientHeight].join();
      if (size === next) return;
      size = next;
      cy.resize();
      try { scene = layout(model, host.clientWidth); }
      catch (err) {
        // Resizing can bring a fixed caption across another fixed object.
        // Preserve the last readable orientation and refit it to the new bounds.
        if (!(err instanceof BMUmlError) || !['CONFLICT', 'NO_SPACE'].includes(err.code)) throw err;
      }
      draw();
    });
    observer.observe(stage);
    return Object.freeze({
      update, select, findModel, selectModel, fit: () => frame(false), reset: () => frame(true),
      on(name, callback) {
        live();
        if (name !== 'select' || typeof callback !== 'function') fail('UNKNOWN_EVENT', 'on');
        listeners.add(callback); return () => listeners.delete(callback);
      },
      destroy() {
        if (destroyed) return;
        destroyed = true; observer.disconnect(); listeners.clear();
        stage.removeEventListener('keydown', keydown);
        cy.destroy(); root.remove(); hosts.delete(host);
      }
    });
  }
  window.bmuml = Object.freeze({ version: VERSION, render, references, BMUmlError });
})(window, window.cytoscape);
