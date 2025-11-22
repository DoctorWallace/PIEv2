(function () {
  function ready(fn) {
    if (document.readyState !== 'loading') {
      fn();
    } else {
      document.addEventListener('DOMContentLoaded', fn);
    }
  }

  ready(function () {
    const cfg = window.InteractiveScheduleConfig;
    if (!cfg || !window.cytoscape || !window.Plotly) {
      return;
    }
    if (window.cytoscapeDagre) {
      cytoscape.use(window.cytoscapeDagre);
    }
    if (window.cytoscapeSvg) {
      cytoscape.use(window.cytoscapeSvg);
    }

    const defaultLots = Array.isArray(cfg.defaultLots) ? cfg.defaultLots : [];
    const defaultRoutes = Array.isArray(cfg.defaultRoutes) ? cfg.defaultRoutes : [];

    const state = {
      cy: null,
      nodes: [],
      edges: [],
      lots: defaultLots.map((item) => ({
        type: item.type || '',
        quantity: item.quantity || 0,
      })),
      routes: defaultRoutes.map((item) => ({
        type: item.type || '',
        route: item.route || (item.steps ? item.steps.join(' → ') : ''),
      })),
      durationsText: JSON.stringify(cfg.defaultDurations || {}, null, 2),
      tTransfer: cfg.tTransfer || 0,
      events: cfg.initialEvents || [],
      makespan: cfg.initialMakespan || 0,
      utilization: cfg.initialUtilization || {},
      playing: false,
      playSpeed: 1.0,
      currentTime: 0,
      lastFrame: null,
      typeFilters: new Set(),
      stationEvents: {},
      wipMax: {},
      edgeMode: false,
      pendingEdgeSource: null,
    };

    const els = {
      labCanvas: document.getElementById('labGraphCanvas'),
      lotList: document.getElementById('lotList'),
      routeList: document.getElementById('routeList'),
      durationTextarea: document.getElementById('durationTextarea'),
      tTransferInput: document.getElementById('tTransferInput'),
      addLotBtn: document.getElementById('addLotBtn'),
      addRouteBtn: document.getElementById('addRouteBtn'),
      recalcBtn: document.getElementById('recalcPlanBtn'),
      validateBtn: document.getElementById('validateRoutesBtn'),
      lotTemplate: document.getElementById('lotTemplate'),
      makespanValue: document.getElementById('makespanValue'),
      sampleFilter: document.getElementById('sampleFilter'),
      instanceFilter: document.getElementById('instanceFilter'),
      typeFilterContainer: document.getElementById('typeFilterContainer'),
      ganttContainer: document.getElementById('plotlyGantt'),
      playToggleBtn: document.getElementById('playToggleBtn'),
      timeSlider: document.getElementById('timeSlider'),
      timeValue: document.getElementById('timeValue'),
      wipSummary: document.getElementById('wipSummary'),
      stationWipCounters: document.getElementById('stationWipCounters'),
      sampleTrackSelect: document.getElementById('sampleTrackSelect'),
      toastContainer: document.getElementById('scheduleToastContainer'),
      labAutolayoutBtn: document.getElementById('labAutolayoutBtn'),
      labSaveLayoutBtn: document.getElementById('labSaveLayoutBtn'),
      labAddEdgeBtn: document.getElementById('labAddEdgeBtn'),
      labReloadBtn: document.getElementById('labReloadBtn'),
      labExportPngBtn: document.getElementById('labExportPngBtn'),
      labExportSvgBtn: document.getElementById('labExportSvgBtn'),
      csvDownloadBtn: document.getElementById('csvDownloadBtn'),
      ganttExportBtn: document.getElementById('ganttExportBtn'),
      selectedNodeName: document.getElementById('selectedNodeName'),
      nodeCapacityInput: document.getElementById('nodeCapacityInput'),
      applyCapacityBtn: document.getElementById('applyCapacityBtn'),
      labBadges: document.getElementById('labBadges'),
    };

    els.durationTextarea.value = state.durationsText;
    els.tTransferInput.value = state.tTransfer;

    function toast(message, level = 'info', timeout = 3000) {
      if (!els.toastContainer) return;
      const div = document.createElement('div');
      div.className = `schedule-toast ${level}`;
      div.textContent = message;
      els.toastContainer.appendChild(div);
      setTimeout(() => {
        div.classList.add('fade');
        setTimeout(() => div.remove(), 500);
      }, timeout);
    }

    function csrfToken() {
      const match = document.cookie.match(/csrftoken=([^;]+)/);
      return match ? match[1] : '';
    }

    function fetchGraph() {
      fetch(cfg.labGraphUrl, { credentials: 'same-origin' })
        .then((res) => res.json())
        .then((data) => {
          state.nodes = data.nodes || [];
          state.edges = data.edges || [];
          initCytoscape();
          if (data.autolayout) {
            runAutolayout();
          }
        })
        .catch(() => toast('No se pudo cargar el laboratorio.', 'error'));
    }

    function createGridImage(capacity) {
      const cap = Math.max(1, capacity || 1);
      const cols = Math.ceil(Math.sqrt(cap));
      const rows = Math.ceil(cap / cols);
      const cell = 12;
      const padding = 4;
      let rects = '';
      for (let i = 0; i < cap; i += 1) {
        const r = Math.floor(i / cols);
        const c = i % cols;
        const x = padding + c * cell;
        const y = padding + r * cell;
        rects += `<rect x="${x}" y="${y}" width="${cell - 2}" height="${cell - 2}" rx="2" fill="#ced4ff" stroke="#5e6ad2" stroke-width="0.6"/>`;
      }
      const width = cols * cell + padding * 2;
      const height = rows * cell + padding * 2;
      const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}">${rects}</svg>`;
      return `url("data:image/svg+xml;charset=utf8,${encodeURIComponent(svg)}")`;
    }

    function initCytoscape() {
      if (!els.labCanvas) return;
      state.cy = cytoscape({
        container: els.labCanvas,
        elements: {
          nodes: state.nodes.map((n) => ({
            data: {
              id: n.id,
              label: n.label,
              capacity: n.capacity,
              badgeLabel: `${n.label}\nCap: ${n.capacity}`,
              gridImage: createGridImage(n.capacity),
            },
            position: { x: n.x * 60, y: n.y * 60 },
          })),
          edges: state.edges.map((e, idx) => ({
            data: {
              id: `${e.source}-${e.target}-${idx}`,
              source: e.source,
              target: e.target,
            },
          })),
        },
        style: [
          {
            selector: 'node',
            style: {
              'background-color': '#dee5ff',
              'background-image': 'data(gridImage)',
              'background-fit': 'cover',
              'border-width': 2,
              'border-color': '#4c6ef5',
              'label': 'data(badgeLabel)',
              'text-valign': 'center',
              'text-halign': 'center',
              'font-size': 12,
              'text-wrap': 'wrap',
              'text-max-width': 80,
            },
          },
          {
            selector: 'edge',
            style: {
              'line-color': '#9e9e9e',
              'target-arrow-color': '#9e9e9e',
              'target-arrow-shape': 'triangle',
              'curve-style': 'bezier',
              'width': 2,
            },
          },
          {
            selector: '.active-node',
            style: {
              'border-color': '#ff6b6b',
              'border-width': 4,
              'box-shadow': '0 0 12px #ff8787',
            },
          },
          {
            selector: '.active-edge',
            style: {
              'line-color': '#ff922b',
              'target-arrow-color': '#ff922b',
              'width': 3,
            },
          },
        ],
        wheelSensitivity: 0.2,
      });

      state.cy.on('dragfree', 'node', () => {
        // mark as dirty
      });

      state.cy.on('tap', 'node', (evt) => {
        const node = evt.target;
        if (state.edgeMode) {
          if (!state.pendingEdgeSource) {
            state.pendingEdgeSource = node.id();
            toast('Selecciona el nodo destino.', 'info', 1500);
          } else {
            if (state.pendingEdgeSource !== node.id()) {
              addEdge(state.pendingEdgeSource, node.id());
            }
            state.pendingEdgeSource = null;
            toggleEdgeMode(false);
          }
          return;
        }
        els.selectedNodeName.value = node.id();
        els.nodeCapacityInput.value = node.data('capacity') || 1;
      });

      state.cy.on('cxttap', 'edge', (evt) => {
        evt.target.remove();
      });

      window.addEventListener('resize', () => {
        state.cy.resize();
        state.cy.fit();
      });

      state.cy.fit();
    }

    function toggleEdgeMode(force) {
      state.edgeMode = force !== undefined ? force : !state.edgeMode;
      state.pendingEdgeSource = null;
      els.labAddEdgeBtn.classList.toggle('active', state.edgeMode);
    }

    function addEdge(source, target) {
      if (!state.cy) return;
      const id = `${source}-${target}-${Date.now()}`;
      const edge = state.cy.add({ group: 'edges', data: { id, source, target } });
      edge.addClass('active-edge');
      setTimeout(() => edge.removeClass('active-edge'), 1500);
    }

    function runAutolayout() {
      if (!state.cy || !state.cy.elements().length) return;
      state.cy.layout({ name: 'dagre', rankDir: 'LR', padding: 30 }).run();
    }

    function saveLayout() {
      if (!state.cy) return;
      const nodes = state.cy.nodes().map((node) => ({
        id: node.id(),
        x: node.position('x') / 60,
        y: node.position('y') / 60,
        capacity: node.data('capacity') || 1,
      }));
      fetch(cfg.labGraphUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken(),
        },
        credentials: 'same-origin',
        body: JSON.stringify({ nodes }),
      })
        .then((res) => {
          if (!res.ok) throw new Error();
          return res.json();
        })
        .then((data) => {
          toast('Layout guardado.', 'success');
          state.nodes = data.nodes || nodes;
        })
        .catch(() => toast('No se pudo guardar el layout.', 'error'));
    }

    function exportGraph(format) {
      if (!state.cy) return;
      if (format === 'png') {
        const png = state.cy.png({ scale: 2, bg: '#ffffff' });
        const a = document.createElement('a');
        a.href = png;
        a.download = 'lab_graph.png';
        a.click();
      } else if (format === 'svg' && state.cy.svg) {
        const svg = state.cy.svg({ bg: '#ffffff' });
        const blob = new Blob([svg], { type: 'image/svg+xml;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'lab_graph.svg';
        a.click();
        URL.revokeObjectURL(url);
      }
    }

    function parseScenarioPayload() {
      const lots = {};
      state.lots.forEach((item) => {
        if (item.type && Number(item.quantity) > 0) {
          lots[item.type] = Number(item.quantity);
        }
      });
      const routes = {};
      state.routes.forEach((item) => {
        if (!item.type || !item.route) return;
        const steps = item.route
          .split('→')
          .map((step) => step.trim())
          .filter(Boolean);
        if (steps.length) {
          routes[item.type] = steps;
        }
      });
      let durations = {};
      try {
        durations = JSON.parse(els.durationTextarea.value || '{}');
      } catch (err) {
        throw new Error('Duraciones no es JSON válido.');
      }
      const tTransfer = parseFloat(els.tTransferInput.value || '0') || 0;
      return { lots, routes, durations, tTransfer };
    }

    function validateRoutes(autoFix = false) {
      if (!state.cy) return { ok: true };
      const nodes = new Set(state.cy.nodes().map((n) => n.id()));
      const edges = new Set(
        state.cy.edges().map((e) => `${e.source().id()}::${e.target().id()}`)
      );
      const missingNodes = [];
      const missingEdges = [];
      state.routes.forEach((route) => {
        if (!route.type || !route.route) return;
        const steps = route.route
          .split('→')
          .map((s) => s.trim())
          .filter(Boolean);
        steps.forEach((step) => {
          if (!nodes.has(step) && !missingNodes.includes(step)) {
            missingNodes.push(step);
          }
        });
        for (let i = 0; i < steps.length - 1; i += 1) {
          const key = `${steps[i]}::${steps[i + 1]}`;
          if (!edges.has(key) && !missingEdges.includes(key)) {
            missingEdges.push(key);
          }
        }
      });

      if (missingNodes.length) {
        toast(`Faltan estaciones en el grafo: ${missingNodes.join(', ')}`, 'error');
        return { ok: false };
      }

      if (missingEdges.length) {
        if (autoFix || window.confirm('Faltan aristas necesarias. ¿Deseas crearlas automáticamente?')) {
          missingEdges.forEach((key) => {
            const [source, target] = key.split('::');
            addEdge(source, target);
          });
          toast('Se añadieron las aristas requeridas.', 'info');
          return { ok: true };
        }
        return { ok: false };
      }
      toast('Rutas validadas correctamente.', 'success', 1500);
      return { ok: true };
    }

    function schedule() {
      let payload;
      try {
        payload = parseScenarioPayload();
      } catch (err) {
        toast(err.message, 'error');
        return;
      }
      if (!Object.keys(payload.lots).length) {
        toast('Agrega al menos un lote.', 'error');
        return;
      }
      const validation = validateRoutes(true);
      if (!validation.ok) return;
      const body = {
        lab_id: cfg.labId,
        scenario: {
          name: cfg.scenarioName || 'Escenario',
          lots: payload.lots,
          routes: payload.routes,
        },
        durations: payload.durations,
        t_transfer: payload.tTransfer,
      };
      fetch(cfg.scheduleApiUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken(),
        },
        credentials: 'same-origin',
        body: JSON.stringify(body),
      })
        .then((res) => {
          if (!res.ok) {
            return res.text().then((text) => {
              throw new Error(text || 'Error');
            });
          }
          return res.json();
        })
        .then((data) => {
          state.events = data.events || [];
          state.makespan = data.makespan_h || 0;
          state.utilization = data.utilization || {};
          state.tTransfer = payload.tTransfer;
          updateAfterSchedule();
          toast('Plan recalculado.', 'success');
        })
        .catch((err) => toast(err.message || 'Error al planificar', 'error'));
    }

    function colorForRatio(ratio) {
      const clamped = Math.max(0, Math.min(1, ratio || 0));
      const red = Math.floor(255 * clamped);
      const green = Math.floor(200 * (1 - clamped));
      return `rgb(${red},${green},120)`;
    }

    function updateNodeUtilization() {
      if (!state.cy || !state.makespan) return;
      const perStation = {};
      Object.entries(state.utilization || {}).forEach(([instance, hours]) => {
        const station = instance.split('#')[0];
        perStation[station] = (perStation[station] || 0) + hours;
      });
      state.cy.nodes().forEach((node) => {
        const hours = perStation[node.id()] || 0;
        const ratio = state.makespan ? hours / state.makespan : 0;
        node.style('background-color', colorForRatio(ratio));
        node.data(
          'badgeLabel',
          `${node.id()}\nCap: ${node.data('capacity') || 1}\nMax WIP: ${state.wipMax[node.id()] || 0}`
        );
      });
      renderBadges(perStation);
    }

    function renderBadges(perStation) {
      if (!els.labBadges || !state.cy) return;
      els.labBadges.innerHTML = '';
      state.cy.nodes().forEach((node) => {
        const station = node.id();
        const hours = perStation[station] || 0;
        const ratio = state.makespan ? hours / state.makespan : 0;
        const badge = document.createElement('div');
        badge.className = 'wip-badge';
        badge.style.border = `1px solid ${colorForRatio(ratio)}`;
        badge.innerHTML = `<strong>${station}</strong> Util: ${(ratio * 100).toFixed(1)}% · Max WIP ${state.wipMax[station] || 0}`;
        els.labBadges.appendChild(badge);
      });
    }

    function updateSelectors() {
      const samples = Array.from(new Set(state.events.map((e) => e.sample))).sort();
      const instances = Array.from(new Set(state.events.map((e) => e.instance))).sort();
      const types = Array.from(new Set(state.events.map((e) => e.type))).sort();

      function fillSelect(select, values) {
        if (!select) return;
        const current = select.value;
        select.innerHTML = '<option value=\"\">Todas</option>';
        values.forEach((value) => {
          const opt = document.createElement('option');
          opt.value = value;
          opt.textContent = value;
          select.appendChild(opt);
        });
        if (values.includes(current)) {
          select.value = current;
        }
      }

      fillSelect(els.sampleFilter, samples);
      fillSelect(els.instanceFilter, instances);

      if (els.sampleTrackSelect) {
        els.sampleTrackSelect.innerHTML = '<option value=\"\">Seguir muestra...</option>';
        samples.forEach((sample) => {
          const opt = document.createElement('option');
          opt.value = sample;
          opt.textContent = sample;
          els.sampleTrackSelect.appendChild(opt);
        });
      }

      if (els.typeFilterContainer) {
        els.typeFilterContainer.innerHTML = '';
        types.forEach((type) => {
          const id = `type-filter-${type}`;
          const wrapper = document.createElement('div');
          wrapper.className = 'form-check form-check-inline';
          const input = document.createElement('input');
          input.type = 'checkbox';
          input.className = 'form-check-input';
          input.id = id;
          input.value = type;
          input.checked = !state.typeFilters.has(type);
          input.addEventListener('change', () => {
            if (input.checked) {
              state.typeFilters.delete(type);
            } else {
              state.typeFilters.add(type);
            }
            renderTimeState(state.currentTime);
          });
          const label = document.createElement('label');
          label.className = 'form-check-label';
          label.setAttribute('for', id);
          label.textContent = type;
          wrapper.appendChild(input);
          wrapper.appendChild(label);
          els.typeFilterContainer.appendChild(wrapper);
        });
      }
    }

    function filteredEvents() {
      const sample = els.sampleFilter ? els.sampleFilter.value : '';
      const instance = els.instanceFilter ? els.instanceFilter.value : '';
      return state.events.filter((event) => {
        if (sample && event.sample !== sample) return false;
        if (instance && event.instance !== instance) return false;
        return true;
      });
    }

    function renderGantt() {
      if (!els.ganttContainer) return;
      const events = filteredEvents();
      const data = events.map((event) => ({
        type: 'bar',
        orientation: 'h',
        x: [event.end_h - event.start_h],
        y: [event.instance],
        base: event.start_h,
        hovertemplate: `<b>${event.sample}</b><br>Tipo: ${event.type}<br>Paso: ${event.step}<br>Inicio: ${event.start_h.toFixed(2)}h<br>Fin: ${event.end_h.toFixed(2)}h<extra></extra>`,
        marker: {
          color: '#5e6ad2',
        },
        name: event.sample,
      }));
      const layout = {
        barmode: 'stack',
        title: '',
        height: Math.max(360, events.length * 22 + 120),
        xaxis: { title: 'Tiempo [h]', rangeslider: { visible: true } },
        yaxis: { title: 'Celda', automargin: true },
        showlegend: false,
      };
      Plotly.react(els.ganttContainer, data, layout, { responsive: true });
    }

    function buildStationEvents() {
      state.stationEvents = {};
      state.wipMax = {};
      state.events.forEach((event) => {
        const list = state.stationEvents[event.step] || [];
        list.push(event);
        state.stationEvents[event.step] = list;
      });
      Object.keys(state.stationEvents).forEach((station) => {
        const list = state.stationEvents[station].sort((a, b) => a.start_h - b.start_h);
        let max = 0;
        for (let t = 0; t < list.length; t += 1) {
          const overlapping = list.filter(
            (ev) => ev.start_h <= list[t].start_h && list[t].start_h < ev.end_h
          );
          if (overlapping.length > max) max = overlapping.length;
        }
        state.wipMax[station] = max;
      });
    }

    function renderTimeState(time) {
      state.currentTime = Math.max(0, Math.min(state.makespan || 0, time));
      if (els.timeSlider) {
        els.timeSlider.value = state.currentTime;
      }
      if (els.timeValue) {
        els.timeValue.textContent = `${state.currentTime.toFixed(2)} h`;
      }
      if (!state.events.length) return;

      const wipPerType = {};
      Object.values(state.stationEvents).forEach((list) => {
        list.forEach((event) => {
          if (event.start_h <= state.currentTime && state.currentTime < event.end_h) {
            if (state.typeFilters.has(event.type)) return;
            wipPerType[event.type] = (wipPerType[event.type] || 0) + 1;
          }
        });
      });
      if (els.wipSummary) {
        els.wipSummary.innerHTML = '';
        Object.entries(wipPerType).forEach(([type, count]) => {
          const badge = document.createElement('div');
          badge.className = 'wip-badge';
          badge.innerHTML = `<strong>${type}</strong> ${count}`;
          els.wipSummary.appendChild(badge);
        });
      }

      if (els.stationWipCounters) {
        els.stationWipCounters.innerHTML = '';
        Object.keys(state.stationEvents).forEach((station) => {
          const count = state.stationEvents[station].filter(
            (event) =>
              event.step === station &&
              event.start_h <= state.currentTime &&
              state.currentTime < event.end_h &&
              !state.typeFilters.has(event.type)
          ).length;
          const badge = document.createElement('div');
          badge.className = 'wip-badge';
          badge.innerHTML = `<strong>${station}</strong> ${count}`;
          els.stationWipCounters.appendChild(badge);
        });
      }

      highlightSample(state.sampleTrackSelect ? state.sampleTrackSelect.value : '', state.currentTime);
    }

    function highlightSample(sampleId, time) {
      if (!state.cy) return;
      state.cy.nodes().removeClass('active-node');
      state.cy.edges().removeClass('active-edge');
      if (!sampleId) return;
      const sampleEvents = state.events.filter((event) => event.sample === sampleId);
      for (let i = 0; i < sampleEvents.length; i += 1) {
        const event = sampleEvents[i];
        if (event.start_h <= time && time < event.end_h) {
          const node = state.cy.getElementById(event.step);
          node.addClass('active-node');
          break;
        }
        if (i < sampleEvents.length - 1) {
          const nextEvent = sampleEvents[i + 1];
          const gap = Math.max(0, nextEvent.start_h - event.end_h);
          const synthetic = state.tTransfer || gap || Math.max(0.05 * event.proc_h, 0.05);
          const windowEnd = event.end_h + synthetic;
          if (time >= event.end_h && time < windowEnd) {
            const edge = state.cy.edges().filter(
              (e) => e.source().id() === event.step && e.target().id() === nextEvent.step
            );
            edge.addClass('active-edge');
            break;
          }
        }
      }
    }

    function tick(timestamp) {
      if (!state.playing) return;
      if (state.lastFrame === null) {
        state.lastFrame = timestamp;
      }
      const delta = (timestamp - state.lastFrame) / 1000;
      state.lastFrame = timestamp;
      const increment = delta * state.playSpeed;
      let nextTime = state.currentTime + increment;
      if (nextTime > state.makespan) {
          nextTime = 0;
      }
      renderTimeState(nextTime);
      requestAnimationFrame(tick);
    }

    function togglePlay() {
      state.playing = !state.playing;
      state.lastFrame = null;
      if (els.playToggleBtn) {
        els.playToggleBtn.innerHTML = state.playing
          ? '<i class="bi bi-pause-fill"></i> Pausa'
          : '<i class="bi bi-play-fill"></i> Play';
      }
      if (state.playing) {
        requestAnimationFrame(tick);
      }
    }

    function updateAfterSchedule() {
      if (!state.events.length) return;
      buildStationEvents();
      updateNodeUtilization();
      updateSelectors();
      renderGantt();
      if (state.makespan && els.timeSlider) {
        els.timeSlider.max = state.makespan;
        els.timeSlider.step = Math.max(0.05, state.makespan / 200);
      }
      if (els.makespanValue) {
        els.makespanValue.textContent = `${state.makespan.toFixed(2)} h`;
      }
      renderTimeState(0);
    }

    function renderDynamicList(container, items, type) {
      if (!container) return;
      container.innerHTML = '';
      items.forEach((item, index) => {
        const row = document.createElement('div');
        row.className = 'dynamic-row';
        const typeInput = document.createElement('input');
        typeInput.className = 'form-control form-control-sm';
        typeInput.placeholder = 'Tipo';
        typeInput.value = item.type || '';
        typeInput.addEventListener('input', () => {
          item.type = typeInput.value.trim();
        });
        row.appendChild(typeInput);
        const valueInput = document.createElement('input');
        valueInput.className = 'form-control form-control-sm';
        if (type === 'lot') {
          valueInput.type = 'number';
          valueInput.min = '0';
          valueInput.placeholder = 'Cantidad';
          valueInput.value = item.quantity || 0;
          valueInput.addEventListener('input', () => {
            item.quantity = Number(valueInput.value);
          });
        } else {
          valueInput.placeholder = 'Estaciones separadas por →';
          valueInput.value = item.route || '';
          valueInput.addEventListener('input', () => {
            item.route = valueInput.value;
          });
        }
        row.appendChild(valueInput);
        const remove = document.createElement('button');
        remove.className = 'btn btn-outline-danger btn-sm';
        remove.type = 'button';
        remove.innerHTML = '<i class="bi bi-trash"></i>';
        remove.addEventListener('click', () => {
          items.splice(index, 1);
          renderDynamicList(container, items, type);
        });
        row.appendChild(remove);
        container.appendChild(row);
      });
    }

    function initDynamicLists() {
      renderDynamicList(els.lotList, state.lots, 'lot');
      renderDynamicList(els.routeList, state.routes, 'route');
      if (els.addLotBtn) {
        els.addLotBtn.addEventListener('click', () => {
          state.lots.push({ type: '', quantity: 1 });
          renderDynamicList(els.lotList, state.lots, 'lot');
        });
      }
      if (els.addRouteBtn) {
        els.addRouteBtn.addEventListener('click', () => {
          state.routes.push({ type: '', route: '' });
          renderDynamicList(els.routeList, state.routes, 'route');
        });
      }
    }

    function attachHandlers() {
      if (els.recalcBtn) {
        els.recalcBtn.addEventListener('click', schedule);
      }
      if (els.validateBtn) {
        els.validateBtn.addEventListener('click', () => validateRoutes(false));
      }
      if (els.labAutolayoutBtn) {
        els.labAutolayoutBtn.addEventListener('click', runAutolayout);
      }
      if (els.labSaveLayoutBtn) {
        els.labSaveLayoutBtn.addEventListener('click', saveLayout);
      }
      if (els.labAddEdgeBtn) {
        els.labAddEdgeBtn.addEventListener('click', () => toggleEdgeMode());
      }
      if (els.labReloadBtn) {
        els.labReloadBtn.addEventListener('click', fetchGraph);
      }
      if (els.labExportPngBtn) {
        els.labExportPngBtn.addEventListener('click', () => exportGraph('png'));
      }
      if (els.labExportSvgBtn) {
        els.labExportSvgBtn.addEventListener('click', () => exportGraph('svg'));
      }
      if (els.ganttExportBtn) {
        els.ganttExportBtn.addEventListener('click', () => {
          if (!els.ganttContainer) return;
          Plotly.downloadImage(els.ganttContainer, {
            format: 'png',
            filename: 'gantt_schedule',
            height: 600,
            width: 1200,
          });
        });
      }
      if (els.applyCapacityBtn) {
        els.applyCapacityBtn.addEventListener('click', () => {
          if (!state.cy) return;
          const nodeId = els.selectedNodeName.value;
          if (!nodeId) return;
          const node = state.cy.getElementById(nodeId);
          const capacity = Math.max(1, parseInt(els.nodeCapacityInput.value || '1', 10));
          node.data('capacity', capacity);
          node.data('gridImage', createGridImage(capacity));
          node.data(
            'badgeLabel',
            `${node.id()}\nCap: ${capacity}\nMax WIP: ${state.wipMax[node.id()] || 0}`
          );
        });
      }
      if (els.sampleFilter) {
        els.sampleFilter.addEventListener('change', () => {
          renderGantt();
        });
      }
      if (els.instanceFilter) {
        els.instanceFilter.addEventListener('change', () => {
          renderGantt();
        });
      }
      if (els.timeSlider) {
        els.timeSlider.addEventListener('input', () => {
          renderTimeState(parseFloat(els.timeSlider.value || '0'));
        });
      }
      if (els.playToggleBtn) {
        els.playToggleBtn.addEventListener('click', togglePlay);
      }
      if (els.sampleTrackSelect) {
        els.sampleTrackSelect.addEventListener('change', () => {
          renderTimeState(state.currentTime);
        });
      }
    }

    initDynamicLists();
    fetchGraph();
    attachHandlers();
    if (state.events.length) {
      updateAfterSchedule();
    }
  });
})();
