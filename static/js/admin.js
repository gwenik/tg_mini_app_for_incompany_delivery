/**
 * SATIYSAR Admin Panel
 */
(function () {
  'use strict';

  const API_URL = window.APP_CONFIG?.apiUrl || '';
  let adminSecret = localStorage.getItem('satiysar_admin_secret') || '';

  function getHeaders() {
    return { 'X-Admin-Secret': adminSecret };
  }

  async function fetchAdmin(path, options = {}) {
    const url = path.startsWith('/') ? path : '/' + path;
    const res = await fetch(url, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...getHeaders(), ...options.headers }
    });
    if (res.status === 403) {
      adminSecret = '';
      localStorage.removeItem('satiysar_admin_secret');
      showDashboard(false);
      throw new Error('Доступ запрещён');
    }
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  }

  function showDashboard(show) {
    document.getElementById('login-prompt').classList.toggle('hidden', show);
    document.getElementById('dashboard').classList.toggle('hidden', !show);
    if (show) {
      loadOrders();
      document.getElementById('admin-secret').value = '';
    }
  }

  document.getElementById('btn-login').addEventListener('click', () => {
    const secret = document.getElementById('admin-secret').value.trim();
    if (!secret) return;
    adminSecret = secret;
    localStorage.setItem('satiysar_admin_secret', secret);
    showDashboard(true);
  });

  if (adminSecret) {
    fetchAdmin('/admin/api/orders?limit=1')
      .then(() => showDashboard(true))
      .catch(() => {});
  }

  // Tabs
  document.querySelectorAll('.admin-tab').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.admin-tab').forEach(b => b.classList.remove('active'));
      document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
      btn.classList.add('active');
      const tab = document.getElementById('tab-' + btn.dataset.tab);
      if (tab) tab.classList.add('active');
      if (btn.dataset.tab === 'menu') loadMenu();
    });
  });

  const statusLabels = {
    pending: 'Ожидает',
    accepted: 'Принят',
    preparing: 'Готовится',
    ready: 'Готов',
    completed: 'Выполнен',
    cancelled: 'Отменён'
  };

  async function loadOrders() {
    const status = document.getElementById('filter-status').value;
    let path = '/admin/api/orders?limit=100';
    if (status) path += '&status=' + status;

    try {
      const orders = await fetchAdmin(path);
      renderOrders(orders);
    } catch (e) {
      document.getElementById('orders-tbody').innerHTML =
        '<tr><td colspan="6">Ошибка загрузки: ' + e.message + '</td></tr>';
    }
  }

  function renderOrders(orders) {
    const tbody = document.getElementById('orders-tbody');
    if (!orders || !orders.length) {
      tbody.innerHTML = '<tr><td colspan="6">Нет заказов</td></tr>';
      return;
    }

    tbody.innerHTML = orders.map(o => {
      const itemsStr = (o.items || []).map(i => `${i.menu_item_name} × ${i.quantity}`).join(', ');
      const date = o.created_at ? new Date(o.created_at).toLocaleString('ru-RU') : '';
      const client = o.user_name + (o.user_username ? ` @${o.user_username}` : '');
      const nextStatuses = getNextStatuses(o.status);

      return `
        <tr>
          <td>#${o.id}</td>
          <td>${escapeHtml(client)}</td>
          <td><span class="order-status-badge ${o.status}">${statusLabels[o.status] || o.status}</span></td>
          <td>${date}</td>
          <td class="order-items-cell">${escapeHtml(itemsStr)}</td>
          <td>
            <div class="order-actions">
              ${nextStatuses.map(s => `<button type="button" class="btn btn-sm btn-secondary" data-order-id="${o.id}" data-status="${s}">${statusLabels[s]}</button>`).join('')}
            </div>
          </td>
        </tr>
      `;
    }).join('');

    tbody.querySelectorAll('[data-order-id]').forEach(btn => {
      btn.addEventListener('click', async () => {
        const id = btn.dataset.orderId;
        const status = btn.dataset.status;
        try {
          await fetchAdmin(`/admin/api/orders/${id}/status?status=${status}`, { method: 'PATCH' });
          loadOrders();
        } catch (e) {
          alert(e.message);
        }
      });
    });
  }

  function getNextStatuses(current) {
    const flow = {
      pending: ['accepted', 'cancelled'],
      accepted: ['preparing', 'cancelled'],
      preparing: ['ready'],
      ready: ['completed'],
      completed: [],
      cancelled: []
    };
    return flow[current] || [];
  }

  document.getElementById('btn-refresh-orders').addEventListener('click', loadOrders);
  document.getElementById('filter-status').addEventListener('change', loadOrders);

  async function loadMenu() {
    try {
      const menu = await fetchAdmin('/admin/api/menu');
      renderMenu(menu);
    } catch (e) {
      document.getElementById('menu-categories').innerHTML = '<p>Ошибка: ' + e.message + '</p>';
    }
  }

  function renderMenu(menu) {
    const container = document.getElementById('menu-categories');
    if (!menu || !menu.length) {
      container.innerHTML = '<p>Меню пусто</p>';
      return;
    }

    container.innerHTML = menu.map(cat => `
      <div class="menu-category-block">
        <h3>${escapeHtml(cat.name)}</h3>
        <div class="menu-items-list">
          ${(cat.items || []).map(item => `
            <div class="menu-item-row" data-id="${item.id}">
              <div class="menu-item-info">
                <div class="menu-item-name">${escapeHtml(item.name)}</div>
                ${item.description ? `<div class="menu-item-desc">${escapeHtml(item.description)}</div>` : ''}
              </div>
              <div class="menu-item-meta">
                <span class="menu-item-available ${item.is_available ? 'yes' : 'no'}">${item.is_available ? 'В наличии' : 'Нет'}</span>
              </div>
              <div class="menu-item-actions">
                <button type="button" class="btn btn-sm btn-secondary btn-toggle" data-id="${item.id}" data-available="${!item.is_available}">
                  ${item.is_available ? 'Скрыть' : 'Показать'}
                </button>
              </div>
            </div>
          `).join('')}
        </div>
      </div>
    `).join('');

    container.querySelectorAll('.btn-toggle').forEach(btn => {
      btn.addEventListener('click', async () => {
        const id = btn.dataset.id;
        const available = btn.dataset.available === 'true';
        try {
          await fetchAdmin(`/admin/api/menu/items/${id}`, {
            method: 'PATCH',
            body: JSON.stringify({ is_available: available })
          });
          loadMenu();
        } catch (e) {
          alert(e.message);
        }
      });
    });
  }

  function escapeHtml(s) {
    if (!s) return '';
    const div = document.createElement('div');
    div.textContent = s;
    return div.innerHTML;
  }
})();
