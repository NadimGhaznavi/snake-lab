// BMUml owns diagram input and selection. This site owns the destinations.
(() => {
  const root = new URL(document.currentScript.dataset.root, location.origin);
  const host = document.getElementById('model');
  const panel = host.nextElementSibling;
  const hint = panel.textContent;
  const view = JSON.parse(document.getElementById('up-data').textContent);
  host.dataset.view = view.type;
  const guide = {
    client: [['Use cases', '#model-client'], ['Admission', 'design/#model-client']],
    admission: [['Matching rules', 'uc-001/#duplicate-detection'], ['Analysis', 'analysis/#model-admission'], ['Design', 'design/#model-admission']],
    storage: [['Commit', 'uc-002/#model-storage'], ['Recovery', 'design/#recovery'], ['Deployment', 'deployment/#model-storage']],
    request: [['Run a simulation', 'uc-001/']],
    selection: [['Module selection', 'uc-001/#module-selection'], ['D-37', 'decisions/#D-37']],
    game: [['Learning calls', 'uc-005/#candidate-learning-calls'], ['Execution', 'design/#executing-a-run']],
    run: [['Execution', 'design/#executing-a-run'], ['Retrieve data', 'uc-002/']],
    attempt: [['Recovery', 'design/#recovery'], ['History', 'design/#ownership-and-history'], ['D-75', 'decisions/#D-75']],
    episode: [['Measurements', 'uc-002/#reading-a-result']],
    observations: [['Observe a run', 'uc-003/'], ['Retrieve data', 'uc-002/']],
    retrieve: [['Retrieve data', 'uc-002/']],
    learning: [['Python interface', 'uc-005/#python-interface'], ['Implementation', 'implementation/#model-learning']],
    memory: [['Select a version', 'uc-001/#module-selection'], ['Registration', 'uc-005/']],
    events: [['Observe a run', 'uc-003/']],
    records: [['Committed results', 'uc-002/'], ['Storage', 'deployment/#model-records']],
    catalogue: [['Register', 'uc-005/'], ['Retrieve source', 'uc-006/']],
    checker: [['Registration', 'uc-005/#model-checker'], ['Deployment', 'deployment/#model-checker']],
    loader: [['Python interface', 'uc-005/#python-interface']],
    sidecar: [['Sidecar rehearsal', 'tests/#sidecar-rehearsal'], ['Commit', 'uc-002/#model-sidecar'], ['Result flow', 'deployment/#result-flow'], ['Components', 'implementation/#model-sidecar']],
    controller: [['Role separation', 'design/#owner-and-database-authority'], ['Evidence', 'tests/#owner-isolation']],
    pine: [['Owner contract', 'implementation/#bmops-controller'], ['Local evidence', 'tests/#pine-rehearsal'], ['E3 assessment', 'iterations/#e3-assessment']],
    pod: [['Attempt handoff', 'deployment/#attempt-handoff'], ['Execution', 'design/#executing-a-run'], ['Components', 'implementation/']],
    service: [['BMOps services', 'deployment/#services-requested-from-bmops'], ['Recovery', 'design/#recovery']],
  };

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
