/**
 * main.js — Frontend interactivity for Student Registration System
 */

'use strict';

// ── Sidebar toggle (mobile) ───────────────────────────────────────
(function() {
  const toggle  = document.getElementById('menuToggle');
  const sidebar = document.getElementById('sidebar');
  if (!toggle || !sidebar) return;

  let overlay = null;

  toggle.addEventListener('click', function() {
    const isOpen = sidebar.classList.toggle('open');
    if (isOpen) {
      overlay = document.createElement('div');
      overlay.style.cssText = 'position:fixed;inset:0;background:rgba(15,31,61,.5);z-index:99;';
      overlay.addEventListener('click', closeSidebar);
      document.body.appendChild(overlay);
    } else {
      closeSidebar();
    }
  });

  function closeSidebar() {
    sidebar.classList.remove('open');
    if (overlay) { overlay.remove(); overlay = null; }
  }
})();


// ── Auto-dismiss flash alerts after 5 s ──────────────────────────
(function() {
  document.querySelectorAll('.alert').forEach(function(alert) {
    setTimeout(function() {
      alert.style.transition = 'opacity .4s';
      alert.style.opacity    = '0';
      setTimeout(function() { alert.remove(); }, 400);
    }, 5000);
  });
})();


// ── Active nav link highlighting via URL ─────────────────────────
(function() {
  const path  = window.location.pathname;
  document.querySelectorAll('.nav-link').forEach(function(link) {
    const href = link.getAttribute('href');
    if (href && href !== '/' && path.startsWith(href)) {
      link.classList.add('active');
    }
  });
})();


// ── Confirm dialogs for destructive actions ───────────────────────
(function() {
  document.querySelectorAll('form[data-confirm]').forEach(function(form) {
    form.addEventListener('submit', function(e) {
      const msg = this.dataset.confirm || 'Are you sure?';
      if (!confirm(msg)) e.preventDefault();
    });
  });
})();


// ── Course search live filter (client-side for instant UX) ───────
(function() {
  const searchInput = document.getElementById('courseSearch');
  if (!searchInput) return;

  searchInput.addEventListener('input', function() {
    const q = this.value.toLowerCase().trim();
    document.querySelectorAll('.course-card').forEach(function(card) {
      const text = card.textContent.toLowerCase();
      card.closest('.course-grid > *') ?
        (card.style.display = text.includes(q) ? '' : 'none') :
        (card.style.display = text.includes(q) ? '' : 'none');
    });
  });
})();


// ── Table row search filter ───────────────────────────────────────
(function() {
  document.querySelectorAll('[data-table-filter]').forEach(function(input) {
    const targetId = input.dataset.tableFilter;
    const table = document.getElementById(targetId);
    if (!table) return;
    input.addEventListener('input', function() {
      const q = this.value.toLowerCase();
      table.querySelectorAll('tbody tr').forEach(function(row) {
        row.style.display = row.textContent.toLowerCase().includes(q) ? '' : 'none';
      });
    });
  });
})();


// ── Animated counters on landing page ────────────────────────────
(function() {
  function animateCounter(el, target, duration) {
    const start = 0;
    const step  = target / (duration / 16);
    let   cur   = start;
    const timer = setInterval(function() {
      cur += step;
      if (cur >= target) { cur = target; clearInterval(timer); }
      el.textContent = Math.round(cur).toLocaleString();
    }, 16);
  }

  const observer = new IntersectionObserver(function(entries) {
    entries.forEach(function(entry) {
      if (entry.isIntersecting) {
        const el = entry.target;
        const target = parseInt(el.textContent.replace(/\D/g, '')) || 0;
        if (target > 0) animateCounter(el, target, 1200);
        observer.unobserve(el);
      }
    });
  }, { threshold: 0.5 });

  document.querySelectorAll('.landing-stat-num, .stat-value').forEach(function(el) {
    observer.observe(el);
  });
})();


// ── Seat bar animation on load ────────────────────────────────────
(function() {
  document.querySelectorAll('.seat-fill-inner, .progress-bar, .att-bar-fill').forEach(function(bar) {
    const targetWidth = bar.style.width;
    bar.style.width = '0%';
    setTimeout(function() {
      bar.style.transition = 'width 0.8s cubic-bezier(0.4,0,0.2,1)';
      bar.style.width = targetWidth;
    }, 100);
  });
})();


// ── Topbar scroll shadow ──────────────────────────────────────────
(function() {
  const topbar = document.querySelector('.topbar');
  if (!topbar) return;
  window.addEventListener('scroll', function() {
    topbar.style.boxShadow = window.scrollY > 10
      ? '0 2px 12px rgba(15,31,61,.10)'
      : 'none';
  }, { passive: true });
})();


// ── Grade calculator (real-time total on grade form rows) ─────────
// (also in course_grades.html inline, this is a fallback)
(function() {
  document.querySelectorAll('.grade-form').forEach(function(form) {
    const inputs = form.querySelectorAll('input[type=number]');
    inputs.forEach(function(input) {
      input.addEventListener('input', function() {
        const int_ = parseFloat(form.querySelector('[name^=internal]').value) || 0;
        const ext  = parseFloat(form.querySelector('[name^=external]').value) || 0;
        const total = int_ + ext;
        const display = form.querySelector('.total-display');
        if (display) display.textContent = total.toFixed(1);
      });
    });
  });
})();


// ── Modal ESC key close ───────────────────────────────────────────
document.addEventListener('keydown', function(e) {
  if (e.key === 'Escape') {
    document.querySelectorAll('.modal-overlay.active').forEach(function(m) {
      m.classList.remove('active');
    });
  }
});


// ── Print report button ───────────────────────────────────────────
(function() {
  const btn = document.getElementById('printReport');
  if (btn) btn.addEventListener('click', function() { window.print(); });
})();


// ── Tooltip on disabled buttons ───────────────────────────────────
(function() {
  document.querySelectorAll('button[disabled]').forEach(function(btn) {
    if (!btn.title) btn.title = 'Not available';
  });
})();
