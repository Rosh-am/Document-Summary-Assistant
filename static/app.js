const $ = (s) => document.querySelector(s);
const $$ = (s) => [...document.querySelectorAll(s)];

let selectedFile = null;
let summaryLength = 'Medium';
let currentResult = null;
let historyCache = [];

/* =========================================================
   UTILITIES
========================================================= */

const toast = (msg) => {
  const t = $('#toast');
  if (!t) return;

  t.textContent = msg;
  t.classList.add('show');

  setTimeout(() => {
    t.classList.remove('show');
  }, 2600);
};

function setView(view) {
  ['startView', 'loadingView', 'resultView'].forEach(id => {
    const el = $('#' + id);

    if (el) {
      el.classList.toggle('hidden', id !== view);
    }
  });
}

function formatBytes(n) {
  if (n < 1024 * 1024) {
    return `${(n / 1024).toFixed(0)} KB`;
  }

  return `${(n / 1024 / 1024).toFixed(2)} MB`;
}

function escapeHtml(s) {
  const d = document.createElement('div');
  d.textContent = s ?? '';
  return d.innerHTML;
}


/* =========================================================
   THEME / APPEARANCE
========================================================= */

const THEME_KEY = 'documind-theme';

function applyTheme(theme, showToast = false) {
  if (theme !== 'dark' && theme !== 'light') {
    theme = 'light';
  }

  document.documentElement.setAttribute('data-theme', theme);

  localStorage.setItem(THEME_KEY, theme);

  const themeBtn = $('#themeBtn');

  if (themeBtn) {
    const icon = themeBtn.querySelector('.theme-icon');

    themeBtn.setAttribute(
      'aria-label',
      theme === 'dark'
        ? 'Switch to light appearance'
        : 'Switch to dark appearance'
    );

    themeBtn.setAttribute(
      'title',
      theme === 'dark'
        ? 'Switch to light appearance'
        : 'Switch to dark appearance'
    );

    if (icon) {
      icon.textContent = theme === 'dark' ? '☀' : '☾';
    }
  }

  if (showToast) {
    toast(
      theme === 'dark'
        ? 'Dark appearance enabled.'
        : 'Light appearance enabled.'
    );
  }
}

function initializeTheme() {
  const savedTheme = localStorage.getItem(THEME_KEY);

  if (savedTheme === 'dark' || savedTheme === 'light') {
    applyTheme(savedTheme);
    return;
  }

  const prefersDark =
    window.matchMedia &&
    window.matchMedia('(prefers-color-scheme: dark)').matches;

  applyTheme(prefersDark ? 'dark' : 'light');
}

function toggleTheme() {
  const currentTheme =
    document.documentElement.getAttribute('data-theme') || 'light';

  const nextTheme =
    currentTheme === 'dark'
      ? 'light'
      : 'dark';

  applyTheme(nextTheme, true);
}

const themeBtn = $('#themeBtn');

if (themeBtn) {
  themeBtn.addEventListener('click', toggleTheme);
}

initializeTheme();


/* =========================================================
   FILE VALIDATION
========================================================= */

const MAX_FILE_SIZE = 25 * 1024 * 1024;

const ALLOWED_TYPES = [
  'application/pdf',
  'image/png',
  'image/jpeg',
  'image/webp',
  'image/tiff'
];

const ALLOWED_EXTENSIONS = [
  'pdf',
  'png',
  'jpg',
  'jpeg',
  'webp',
  'tif',
  'tiff'
];

function isValidFile(file) {
  if (!file) {
    toast('Please select a document.');
    return false;
  }

  if (file.size > MAX_FILE_SIZE) {
    toast('File is too large. Maximum size is 25 MB.');
    return false;
  }

  const extension =
    file.name
      .split('.')
      .pop()
      .toLowerCase();

  const validType =
    ALLOWED_TYPES.includes(file.type);

  const validExtension =
    ALLOWED_EXTENSIONS.includes(extension);

  if (!validType && !validExtension) {
    toast(
      'Unsupported file. Use PDF, PNG, JPG, WEBP or TIFF.'
    );

    return false;
  }

  return true;
}


/* =========================================================
   FILE SELECTION
========================================================= */

function selectFile(file) {
  if (!isValidFile(file)) {
    return;
  }

  selectedFile = file;

  const fileName = $('#fileName');
  const fileMeta = $('#fileMeta');
  const selectedFileBox = $('#selectedFile');
  const analyzeBtn = $('#analyzeBtn');

  if (fileName) {
    fileName.textContent = file.name;
  }

  if (fileMeta) {
    fileMeta.textContent =
      `${formatBytes(file.size)} · ${file.type || 'document'}`;
  }

  if (selectedFileBox) {
    selectedFileBox.classList.remove('hidden');
  }

  if (analyzeBtn) {
    analyzeBtn.disabled = false;
  }
}

const browseBtn = $('#browseBtn');
const fileInput = $('#fileInput');
const removeFile = $('#removeFile');

if (browseBtn && fileInput) {
  browseBtn.onclick = (e) => {
    e.stopPropagation();
    fileInput.click();
  };
}

if (fileInput) {
  fileInput.onchange = (e) => {
    if (e.target.files[0]) {
      selectFile(e.target.files[0]);
    }
  };
}

if (removeFile) {
  removeFile.onclick = () => {
    selectedFile = null;

    if (fileInput) {
      fileInput.value = '';
    }

    const selectedFileBox = $('#selectedFile');
    const analyzeBtn = $('#analyzeBtn');

    if (selectedFileBox) {
      selectedFileBox.classList.add('hidden');
    }

    if (analyzeBtn) {
      analyzeBtn.disabled = true;
    }
  };
}


/* =========================================================
   DRAG & DROP
========================================================= */

const dz = $('#dropZone');

if (dz) {
  ['dragenter', 'dragover'].forEach(ev => {
    dz.addEventListener(ev, e => {
      e.preventDefault();
      e.stopPropagation();

      dz.classList.add('drag');
    });
  });

  ['dragleave', 'drop'].forEach(ev => {
    dz.addEventListener(ev, e => {
      e.preventDefault();
      e.stopPropagation();

      dz.classList.remove('drag');
    });
  });

  dz.addEventListener('drop', e => {
    const f = e.dataTransfer.files[0];

    if (f) {
      selectFile(f);
    }
  });

  dz.addEventListener('click', e => {
    if (e.target.closest('button')) {
      return;
    }

    if (fileInput) {
      fileInput.click();
    }
  });
}


/* =========================================================
   SUMMARY DEPTH
========================================================= */

$$('#depthOptions button').forEach(btn => {
  btn.onclick = () => {

    $$('#depthOptions button').forEach(b => {
      b.classList.remove('active');
    });

    btn.classList.add('active');

    summaryLength =
      btn.dataset.depth || 'Medium';
  };
});


/* =========================================================
   LOADING STATE
========================================================= */

function setLoading(message, progress, step) {

  const loadingMessage = $('#loadingMessage');
  const progressBar = $('#progressBar');
  const step02 = $('#step02');
  const step03 = $('#step03');

  if (loadingMessage) {
    loadingMessage.textContent = message;
  }

  if (progressBar) {
    progressBar.style.width = `${progress}%`;
  }

  if (step02) {
    step02.classList.toggle(
      'done',
      step >= 2
    );
  }

  if (step03) {
    step03.classList.toggle(
      'done',
      step >= 3
    );
  }
}


/* =========================================================
   DOCUMENT ANALYSIS
========================================================= */

const analyzeBtn = $('#analyzeBtn');

if (analyzeBtn) {

  analyzeBtn.onclick = async () => {

    if (!selectedFile) {
      toast('Please select a document first.');
      return;
    }

    setView('loadingView');

    setLoading(
      'Reading the document',
      18,
      1
    );

    const timer1 = setTimeout(() => {
      setLoading(
        'Understanding the content',
        52,
        2
      );
    }, 500);

    const timer2 = setTimeout(() => {
      setLoading(
        'Shaping the executive brief',
        78,
        3
      );
    }, 1100);

    const form = new FormData();

    form.append(
      'file',
      selectedFile
    );

    form.append(
      'summary_length',
      summaryLength
    );

    try {

      const res = await fetch(
        '/api/analyze',
        {
          method: 'POST',
          body: form
        }
      );

      clearTimeout(timer1);
      clearTimeout(timer2);

      let data;

      try {
        data = await res.json();
      } catch {
        throw new Error(
          'The server returned an invalid response.'
        );
      }

      if (!res.ok) {
        throw new Error(
          data.detail || 'Analysis failed.'
        );
      }

      setLoading(
        'Brief ready',
        100,
        3
      );

      await new Promise(
        r => setTimeout(r, 350)
      );

      renderResult(data);

      await loadHistory();

    } catch (err) {

      clearTimeout(timer1);
      clearTimeout(timer2);

      setView('startView');

      toast(
        err.message ||
        'Something went wrong.'
      );
    }
  };
}


/* =========================================================
   RESULT RENDERING
========================================================= */

function renderResult(r) {

  currentResult = r;

  setView('resultView');

  const resultTitle = $('#resultTitle');
  const resultMeta = $('#resultMeta');
  const resultMethod = $('#resultMethod');

  if (resultTitle) {
    resultTitle.textContent =
      r.filename || 'Document';
  }

  if (resultMeta) {

    const pages =
      Number(r.pages || 0);

    const characters =
      Number(
        r.stats?.characters || 0
      );

    resultMeta.textContent =
      `${pages} page${pages === 1 ? '' : 's'} · ` +
      `${characters.toLocaleString()} characters · ` +
      `${r.summary_length || summaryLength} brief`;
  }

  /* ---------- Metrics ---------- */

  const stats = r.stats || {};

  const metrics = [

    [
      'Words',
      Number(
        stats.words || 0
      ).toLocaleString(),
      'source volume'
    ],

    [
      'Sentences',
      Number(
        stats.sentences || 0
      ).toLocaleString(),
      'content units'
    ],

    [
      'Read time',
      `${Number(
        stats.reading_minutes || 0
      ).toFixed(1)} min`,
      'at 200 wpm'
    ],

    [
      'Clarity',
      `${Math.round(
        Number(
          stats.readability || 0
        )
      )}/100`,
      'readability score'
    ]

  ];

  const metricsEl =
    $('#metrics');

  if (metricsEl) {

    metricsEl.innerHTML =
      metrics.map(x => `
        <div class="metric">

          <div class="value">
            ${escapeHtml(x[1])}
          </div>

          <div class="label">
            ${escapeHtml(x[0])}
          </div>

          <div class="hint">
            ${escapeHtml(x[2])}
          </div>

        </div>
      `).join('');
  }


  /* ---------- Summary ---------- */

  const summaryText =
    $('#summaryText');

  if (summaryText) {
    summaryText.textContent =
      r.summary || '';
  }


  /* ---------- Key Points ---------- */

  const keyPoints =
    $('#keyPoints');

  if (keyPoints) {

    const points =
      Array.isArray(r.key_points)
        ? r.key_points
        : [];

    keyPoints.innerHTML =
      points.map(p => `
        <div class="point">

          <i></i>

          <span>
            ${escapeHtml(p)}
          </span>

        </div>
      `).join('');
  }


  /* ---------- Keywords ---------- */

  const keywords =
    $('#keywords');

  if (keywords) {

    const list =
      Array.isArray(r.keywords)
        ? r.keywords
        : [];

    keywords.innerHTML =
      list.map(k => `
        <span class="tag">
          ${escapeHtml(k)}
        </span>
      `).join('');
  }


  /* ---------- Clarity ---------- */

  const score =
    Math.round(
      Number(
        stats.readability || 0
      )
    );

  const clarityValue =
    $('#clarityValue');

  const clarityLabel =
    $('#clarityLabel');

  const clarityRing =
    $('#clarityRing');

  if (clarityValue) {
    clarityValue.textContent =
      score;
  }

  if (clarityLabel) {
    clarityLabel.textContent =
      stats.readability_label ||
      'Clarity';
  }

  if (clarityRing) {

    const angle =
      Math.max(
        0,
        Math.min(
          100,
          score
        )
      ) * 3.6;

    clarityRing.style.background =
      `conic-gradient(
        var(--violet) ${angle}deg,
        var(--ring-track) ${angle}deg
      )`;
  }


  /* ---------- Suggestions ---------- */

  const suggestions =
    $('#suggestions');

  if (suggestions) {

    const list =
      Array.isArray(r.suggestions)
        ? r.suggestions
        : [];

    suggestions.innerHTML =
      list.map(s => `
        <div class="cue">
          ${escapeHtml(s)}
        </div>
      `).join('');
  }


  /* ---------- Security ---------- */

  const sec =
    r.security || {
      count: 0,
      types: []
    };

  const sb =
    $('#securityBox');

  if (sb) {

    sb.className =
      'security-box' +
      (sec.count ? ' warn' : '');

    sb.textContent =
      sec.count
        ? `Review flag: ${sec.count} potentially sensitive string${sec.count === 1 ? '' : 's'} masked in the displayed analysis.`
        : 'Document check: no obvious secret-like strings detected.';
  }


  /* ---------- Extracted Text ---------- */

  const extractedText =
    $('#extractedText');

  if (extractedText) {
    extractedText.textContent =
      r.safe_text || '';
  }


  /* ---------- Extraction Method ---------- */

  if (resultMethod) {
    resultMethod.textContent =
      r.method
        ? `Extraction method · ${r.method}`
        : '';
  }

  const methodBadge = $('#methodBadge');

  if (methodBadge) {
    methodBadge.textContent =
      r.method || '';
  }


  /* ---------- JSON ---------- */

  const jsonData =
    $('#jsonData');

  if (jsonData) {

    jsonData.textContent =
      JSON.stringify(
        {
          summary_length:
            r.summary_length,

          pages:
            r.pages,

          statistics:
            r.stats,

          keywords:
            r.keywords,

          security_scan:
            r.security,

          extraction_method:
            r.method
        },
        null,
        2
      );
  }
}


/* =========================================================
   RESULT TABS
========================================================= */

$$('.tab').forEach(tab => {

  tab.onclick = () => {

    $$('.tab').forEach(t => {
      t.classList.remove('active');
    });

    tab.classList.add('active');

    $$('.tab-panel').forEach(panel => {
      panel.classList.add('hidden');
    });

    const target =
      $('#' + tab.dataset.tab);

    if (target) {
      target.classList.remove('hidden');
    }
  };
});


/* =========================================================
   COPY EXTRACTED TEXT
========================================================= */

const copyText =
  $('#copyText');

if (copyText) {

  copyText.onclick =
    async () => {

      const extracted =
        $('#extractedText');

      if (!extracted) {
        return;
      }

      try {

        await navigator.clipboard.writeText(
          extracted.textContent || ''
        );

        toast(
          'Extracted text copied.'
        );

      } catch {

        toast(
          'Copy is unavailable here.'
        );
      }
    };
}


/* =========================================================
   EXPORT RESULT
========================================================= */

const exportBtn =
  $('#exportBtn');

if (exportBtn) {

  exportBtn.onclick =
    () => {

      if (!currentResult) {
        return;
      }

      const payload = {

        file:
          currentResult.filename,

        summary:
          currentResult.summary,

        key_points:
          currentResult.key_points,

        keywords:
          currentResult.keywords,

        statistics:
          currentResult.stats,

        extraction_method:
          currentResult.method
      };

      const blob =
        new Blob(
          [
            JSON.stringify(
              payload,
              null,
              2
            )
          ],
          {
            type:
              'application/json'
          }
        );

      const url =
        URL.createObjectURL(blob);

      const a =
        document.createElement('a');

      a.href = url;

      a.download =
        `${currentResult.filename.replace(/\.[^.]+$/, '')}_brief.json`;

      document.body.appendChild(a);

      a.click();

      a.remove();

      URL.revokeObjectURL(url);

      toast(
        'Executive brief exported.'
      );
    };
}


/* =========================================================
   NEW ANALYSIS
========================================================= */

const newBtn =
  $('#newBtn');

if (newBtn) {

  newBtn.onclick =
    () => {

      if (removeFile) {
        removeFile.click();
      }

      currentResult = null;

      setView('startView');

      window.scrollTo({
        top: 0,
        behavior: 'smooth'
      });
    };
}


/* =========================================================
   HISTORY NAVIGATION
========================================================= */

const historyBtn =
  $('#historyBtn');

if (historyBtn) {

  historyBtn.onclick =
    () => {

      const sidebar =
        document.querySelector(
          '.sidebar'
        );

      if (sidebar) {

        sidebar.scrollIntoView({
          behavior: 'smooth',
          block: 'start'
        });
      }
    };
}


/* =========================================================
   HISTORY
========================================================= */

async function loadHistory() {

  try {

    const res =
      await fetch(
        '/api/history'
      );

    if (!res.ok) {
      throw new Error(
        'Unable to load history.'
      );
    }

    historyCache =
      await res.json();

    renderHistory(
      historyCache
    );

  } catch {

    /*
      History failure should never
      break the main application.
    */
  }
}


function renderHistory(items) {

  const list =
    $('#historyList');

  if (!list) {
    return;
  }

  if (!items.length) {

    list.innerHTML = `
      <div class="empty-history">
        No briefs yet.<br>
        Completed analyses will live here.
      </div>
    `;

    return;
  }

  list.innerHTML =
    items.map(i => `
      <div class="history-item">

        <button
          type="button"
          data-id="${escapeHtml(i.id)}"
        >

          <div class="history-name">
            ${escapeHtml(i.filename)}
          </div>

          <div class="history-meta">

            ${escapeHtml(i.summary_length)}

            ·

            ${new Date(i.created_at)
              .toLocaleString(
                [],
                {
                  month: 'short',
                  day: 'numeric',
                  hour: '2-digit',
                  minute: '2-digit'
                }
              )}

          </div>

        </button>

      </div>
    `).join('');

  $$('#historyList button')
    .forEach(button => {

      button.onclick =
        async () => {

          try {

            const res =
              await fetch(
                '/api/history/' +
                button.dataset.id
              );

            if (!res.ok) {
              throw new Error(
                'Unable to open this brief.'
              );
            }

            const result =
              await res.json();

            renderResult(result);

            window.scrollTo({
              top: 0,
              behavior: 'smooth'
            });

          } catch (err) {

            toast(
              err.message ||
              'Unable to open brief.'
            );
          }
        };
    });
}


/* =========================================================
   HISTORY SEARCH
========================================================= */

const historySearch =
  $('#historySearch');

if (historySearch) {

  historySearch.oninput =
    e => {

      const q =
        e.target.value
          .toLowerCase()
          .trim();

      renderHistory(
        historyCache.filter(i => {

          const filename =
            String(
              i.filename || ''
            ).toLowerCase();

          const length =
            String(
              i.summary_length || ''
            ).toLowerCase();

          return (
            filename.includes(q) ||
            length.includes(q)
          );
        })
      );
    };
}


/* =========================================================
   CLEAR HISTORY
========================================================= */

const clearHistory =
  $('#clearHistory');

if (clearHistory) {

  clearHistory.onclick =
    async () => {

      if (!historyCache.length) {

        toast(
          'History is already empty.'
        );

        return;
      }

      try {

        const res =
          await fetch(
            '/api/history',
            {
              method: 'DELETE'
            }
          );

        if (!res.ok) {
          throw new Error(
            'Unable to clear history.'
          );
        }

        historyCache = [];

        renderHistory([]);

        toast(
          'Analysis history cleared.'
        );

      } catch (err) {

        toast(
          err.message ||
          'Unable to clear history.'
        );
      }
    };
}


/* =========================================================
   INITIALIZATION
========================================================= */

document.addEventListener(
  'DOMContentLoaded',
  () => {

    initializeTheme();

    loadHistory();

  }
);
