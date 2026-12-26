// BMUml owns diagram input and selection. This site owns the destinations.
(() => {
  const root = new URL(document.currentScript.dataset.root, location.origin);
  const host = document.getElementById('model');
  const panel = host.nextElementSibling;
  const hint = panel.textContent;
  const view = JSON.parse(document.getElementById('up-data').textContent);
  host.dataset.view = view.type;
  const guide = {
    client: [['Use cases', '#model-client'], ['Design', 'design/#model-client']],
    admission: [['Analysis', 'analysis/#model-admission'], ['Design', 'design/#model-admission']],
    storage: [['Design', 'design/#model-storage'], ['Deployment', 'deployment/#model-storage']],
    checker: [['Design', 'design/#model-checker'], ['Deployment', 'deployment/#model-checker']],
    request: [['Run a simulation', 'uc-001/']],
    selection: [['Module selection', 'uc-001/#module-selection']],
    game: [['Run a simulation', 'uc-001/'], ['Execution', 'design/#executing-a-run']],
    run: [['Execution', 'design/#executing-a-run'], ['Retrieve data', 'uc-002/']],
    episode: [['Retrieve data', 'uc-002/']],
    observations: [['Observe a run', 'uc-003/'], ['Retrieve data', 'uc-002/']],
    retrieve: [['Retrieve data', 'uc-002/']],
    learning: [['Python contract', 'uc-001/#proposed-python-contract']],
    records: [['Retrieve data', 'uc-002/']],
  };
  const services = ['BMOps services', 'deployment/#services-requested-from-bmops'];
  const release = ['Delivery and recovery', 'deployment/#delivery-and-recovery-rehearsal'];
  for (const id of ['storage', 'checker', 'learning', 'service']) {
    (guide[id] ??= []).push(services);
  }
  for (const id of ['service-image', 'checker-image', 'learning-image']) guide[id] = [release];

  if (!window.bmuml) {
    host.hidden = true;
    panel.textContent = 'Diagram unavailable. Use the documentation links above.';
    return;
  }
  const diagram = bmuml.render(host, view);
  diagram.on('select', item => {
    panel.replaceChildren();
    if (!item) { panel.textContent = hint; return; }
    if (item.type === 'use-case') {
      location.assign(new URL(item.modelId.toLowerCase() + '/', root));
      return;
    }
    const label = document.createElement('strong');
    label.textContent = item.name || item.label || 'Related material';
    panel.append(label);
    const links = guide[item.modelId] || [['Test scenarios', 'tests/']];
    for (const [title, path] of links) {
      const url = new URL(path, root);
      if (url.pathname === location.pathname && url.hash.startsWith('#model-')) continue;
      const a = document.createElement('a');
      a.href = url.href;
      a.textContent = title;
      panel.append(a);
    }
  });
  function follow() {
    if (!location.hash.startsWith('#model-')) return;
    const key = location.hash.slice(7);
    if (view.useCases?.some(goal => goal.modelId === key)) return;
    if (diagram.selectModel(key)) host.scrollIntoView({block: 'start'});
  }
  window.addEventListener('hashchange', follow);
  follow();
})();
