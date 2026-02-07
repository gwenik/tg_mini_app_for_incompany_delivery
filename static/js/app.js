/**
 * SATIYSAR Food Order — Mini App
 */
(function () {
  'use strict';

  const API_URL = window.APP_CONFIG?.apiUrl || '';
  const tg = window.Telegram?.WebApp;

  let user = { telegram_id: 0, username: '', first_name: '', last_name: '' };
  let menu = [];
  let cart = {};
  let currentCategory = null;

  // Parse initData from Telegram
  function initTelegram() {
    if (tg) {
      tg.ready();
      tg.expand();
      tg.enableClosingConfirmation();

      const initData = tg.initDataUnsafe?.user;
      if (initData) {
        user = {
          telegram_id: initData.id,
          username: initData.username || '',
          first_name: initData.first_name || '',
          last_name: initData.last_name || ''
        };
      }
    }
    // Fallback for testing in browser
    if (!user.telegram_id && window.location.search) {
      const params = new URLSearchParams(window.location.search);
      user.telegram_id = parseInt(params.get('tg_id') || '0', 10) || 123456789;
      user.username = params.get('username') || 'test_user';
      user.first_name = params.get('first_name') || 'Тестовый';
    }
  }

  function showToast(msg, isSuccess = false) {
    const el = document.getElementById('toast');
    el.textContent = msg;
    el.className = 'toast visible' + (isSuccess ? ' success' : '');
    setTimeout(() => el.classList.remove('visible'), 2500);
  }

  async function fetchAPI(path, options = {}) {
    // Относительный путь — страница всегда с того же сервера, что и API
    const url = path.startsWith('/') ? path : '/' + path;
    const res = await fetch(url, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...options.headers }
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || 'Ошибка запроса');
    }
    return res.json();
  }

  async function loadMenu() {
    try {
      menu = await fetchAPI('/api/menu');
      renderCategories();
      renderMenu();
    } catch (e) {
      showToast('Не удалось загрузить меню: ' + e.message);
    }
  }

  function renderCategories() {
    const container = document.getElementById('category-tabs');
    container.innerHTML = menu.map(cat => `
      <button type="button" class="tab" data-id="${cat.id}">${cat.icon} ${cat.name}</button>
    `).join('');

    container.querySelectorAll('.tab').forEach(btn => {
      btn.addEventListener('click', () => {
        container.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
        btn.classList.add('active');
        currentCategory = menu.find(c => c.id === parseInt(btn.dataset.id, 10));
        document.getElementById('category-title').textContent = currentCategory ? `${currentCategory.icon} ${currentCategory.name}` : '';
        renderMenu();
      });
    });

    if (menu.length && !currentCategory) {
      currentCategory = menu[0];
      container.querySelector('.tab')?.classList.add('active');
      document.getElementById('category-title').textContent = `${currentCategory.icon} ${currentCategory.name}`;
    }
  }

  function renderMenu() {
    const grid = document.getElementById('menu-grid');
    if (!currentCategory) {
      grid.innerHTML = '';
      return;
    }

    grid.innerHTML = currentCategory.items.map(item => {
      const qty = cart[item.id] || 0;
      return `
        <div class="menu-card">
          <div class="menu-card-info">
            <div class="menu-card-name">${escapeHtml(item.name)}</div>
            ${item.description ? `<div class="menu-card-desc">${escapeHtml(item.description)}</div>` : ''}
            <div class="menu-card-price">${item.points ? item.points + ' баллов' : 'Бесплатно'}</div>
          </div>
          <div class="menu-card-actions">
            <div class="quantity-control">
              <button type="button" class="qty-btn" data-id="${item.id}" data-action="minus" ${qty === 0 ? 'disabled' : ''}>−</button>
              <span class="qty-value">${qty}</span>
              <button type="button" class="qty-btn" data-id="${item.id}" data-action="plus">+</button>
            </div>
          </div>
        </div>
      `;
    }).join('');

    grid.querySelectorAll('.qty-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const id = parseInt(btn.dataset.id, 10);
        const action = btn.dataset.action;
        if (action === 'plus') cart[id] = (cart[id] || 0) + 1;
        else if (cart[id] > 0) cart[id]--;
        saveCart();
        updateCartUI();
        renderMenu();
      });
    });
  }

  function escapeHtml(s) {
    const div = document.createElement('div');
    div.textContent = s;
    return div.innerHTML;
  }

  function saveCart() {
    try {
      localStorage.setItem('satiysar_cart', JSON.stringify(cart));
    } catch (_) {}
  }

  function loadCart() {
    try {
      const s = localStorage.getItem('satiysar_cart');
      if (s) cart = JSON.parse(s);
    } catch (_) {}
  }

  function getCartTotal() {
    return Object.values(cart).reduce((a, b) => a + b, 0);
  }

  function updateCartUI() {
    const total = getCartTotal();
    document.getElementById('cart-badge').textContent = total;
    document.getElementById('cart-empty').classList.toggle('visible', total === 0);
    document.getElementById('cart-footer').classList.toggle('hidden', total === 0);

    const container = document.getElementById('cart-items');
    container.innerHTML = '';
    if (total === 0) return;

    for (const [idStr, qty] of Object.entries(cart)) {
      if (qty <= 0) continue;
      const id = parseInt(idStr, 10);
      const item = findAllMenuItems().find(i => i.id === id);
      const name = item ? item.name : `Товар #${id}`;
      container.innerHTML += `
        <div class="cart-item">
          <span class="cart-item-name">${escapeHtml(name)}</span>
          <span class="cart-item-qty">× ${qty}</span>
        </div>
      `;
    }
  }

  function findAllMenuItems() {
    const items = [];
    menu.forEach(cat => {
      (cat.items || []).forEach(i => items.push(i));
    });
    return items;
  }

  document.getElementById('btn-clear-cart').addEventListener('click', () => {
    cart = {};
    saveCart();
    updateCartUI();
    renderMenu();
    showToast('Корзина очищена');
  });

  document.getElementById('btn-order').addEventListener('click', async () => {
    const items = Object.entries(cart)
      .filter(([, q]) => q > 0)
      .map(([id, qty]) => ({ menu_item_id: parseInt(id, 10), quantity: qty }));

    if (!items.length) {
      showToast('Добавьте товары в корзину');
      return;
    }

    if (!user.telegram_id) {
      showToast('Откройте приложение через Telegram');
      return;
    }

    const btn = document.getElementById('btn-order');
    btn.disabled = true;

    try {
      await fetchAPI('/api/orders', {
        method: 'POST',
        body: JSON.stringify({
          telegram_id: user.telegram_id,
          username: user.username,
          first_name: user.first_name,
          last_name: user.last_name,
          items,
          comment: document.getElementById('order-comment').value?.trim() || null
        })
      });

      cart = {};
      saveCart();
      updateCartUI();
      renderMenu();
      document.getElementById('order-comment').value = '';
      showToast('Заказ успешно оформлен!', true);
      loadOrders();
      if (tg) tg.close();
    } catch (e) {
      showToast('Ошибка: ' + e.message);
    } finally {
      btn.disabled = false;
    }
  });

  async function loadOrders() {
    if (!user.telegram_id) return;
    try {
      const orders = await fetchAPI(`/api/orders/${user.telegram_id}`);
      renderOrders(orders);
    } catch (_) {}
  }

  function renderOrders(orders) {
    const container = document.getElementById('orders-list');
    const statusLabels = {
      pending: 'Ожидает',
      accepted: 'Принят',
      preparing: 'Готовится',
      ready: 'Готов',
      completed: 'Выполнен',
      cancelled: 'Отменён'
    };

    if (!orders || !orders.length) {
      container.innerHTML = '<p style="color:var(--text-secondary);padding:24px;text-align:center;">Заказов пока нет</p>';
      return;
    }

    container.innerHTML = orders.map(o => `
      <div class="order-card">
        <div class="order-card-header">
          <span class="order-id">Заказ #${o.id}</span>
          <span class="order-status ${o.status}">${statusLabels[o.status] || o.status}</span>
        </div>
        <div class="order-date">${formatDate(o.created_at)}</div>
        <div class="order-items-list">
          ${(o.items || []).map(i => `<div><span>${escapeHtml(i.menu_item_name)}</span> × ${i.quantity}</div>`).join('')}
        </div>
      </div>
    `).join('');
  }

  function formatDate(s) {
    if (!s) return '';
    const d = new Date(s);
    return d.toLocaleString('ru-RU', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  }

  function switchView(viewName) {
    document.querySelectorAll('.nav-btn').forEach(b => {
      b.classList.toggle('active', b.dataset.view === viewName);
    });
    const map = { menu: 'menu-section', cart: 'cart-section', orders: 'orders-section' };
    document.querySelectorAll('.main > section').forEach(s => {
      s.classList.toggle('active', s.id === map[viewName]);
    });
    if (viewName === 'orders') loadOrders();
  }

  document.querySelectorAll('.nav-btn').forEach(btn => {
    btn.addEventListener('click', () => switchView(btn.dataset.view));
  });

  // Initial state: menu active
  document.getElementById('menu-section')?.classList.add('active');

  // Init
  initTelegram();
  loadCart();
  loadMenu().then(() => {
    updateCartUI();
  });
})();
