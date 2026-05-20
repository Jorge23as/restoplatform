const API_URL = import.meta.env.PUBLIC_API_URL || 'http://localhost:8000';

class ApiError extends Error {
  constructor(message, status, data) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

function getToken() {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem('token');
}

export function setAuth(token, user) {
  localStorage.setItem('token', token);
  localStorage.setItem('user', JSON.stringify(user));
}

export function clearAuth() {
  localStorage.removeItem('token');
  localStorage.removeItem('user');
}

export function getUser() {
  if (typeof window === 'undefined') return null;
  const raw = localStorage.getItem('user');
  return raw ? JSON.parse(raw) : null;
}

export async function api(path, opts = {}) {
  const token = getToken();
  const isFormData = opts.body instanceof FormData;
  const isUrlEncoded = opts.body instanceof URLSearchParams;

  const headers = {
    ...(token && { Authorization: `Bearer ${token}` }),
    ...opts.headers,
  };

  if (!isFormData && !isUrlEncoded && opts.body) {
    headers['Content-Type'] = 'application/json';
  }

  const res = await fetch(`${API_URL}${path}`, { ...opts, headers });

  if (!res.ok) {
    let data;
    try { data = await res.json(); } catch { data = { detail: res.statusText }; }
    throw new ApiError(data.detail || 'Error en la API', res.status, data);
  }

  if (res.status === 204) return null;
  return res.json();
}

// Helpers
export const login = async (email, password) => {
  const form = new URLSearchParams({ username: email, password });
  const res = await fetch(`${API_URL}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: form,
  });
  if (!res.ok) {
    const data = await res.json();
    throw new ApiError(data.detail || 'Login fallido', res.status, data);
  }
  const data = await res.json();
  setAuth(data.access_token, {
    id: data.user_id,
    nombre: data.nombre,
    rol: data.rol,
  });
  return data;
};

export const registro = (data) =>
  api('/auth/registro', { method: 'POST', body: JSON.stringify(data) });

export const me = () => api('/auth/me');

// Productos
export const getProductos = (sede_id, categoria) => {
  const params = new URLSearchParams();
  if (sede_id) params.set('sede_id', sede_id);
  if (categoria) params.set('categoria', categoria);
  return api(`/productos?${params}`);
};

// Pedidos
export const crearPedido = (data) =>
  api('/pedidos', { method: 'POST', body: JSON.stringify(data) });
export const misPedidos = () => api('/pedidos/mis');
export const pedidosSede = (estado) =>
  api(`/pedidos/sede${estado ? `?estado=${estado}` : ''}`);
export const cambiarEstadoPedido = (id, accion) =>
  api(`/pedidos/${id}/${accion}`, { method: 'PATCH' });

// Reservas
export const getMesas = (sede_id) => api(`/reservas/mesas/${sede_id}`);
export const disponibilidad = (sede_id, fecha) =>
  api(`/reservas/disponibilidad/${sede_id}?fecha=${encodeURIComponent(fecha)}`);
export const crearReserva = (data) =>
  api('/reservas', { method: 'POST', body: JSON.stringify(data) });

// Pagos
export const iniciarPago = (pedido_id) =>
  api(`/pagos/iniciar/${pedido_id}`, { method: 'POST' });

// Admin
export const adminListarUsuarios = (rol) =>
  api(`/admin/usuarios${rol ? `?rol=${rol}` : ''}`);
export const adminCrearUsuario = (data) =>
  api('/admin/usuarios', { method: 'POST', body: JSON.stringify(data) });
export const adminActualizarUsuario = (id, data) =>
  api(`/admin/usuarios/${id}`, { method: 'PATCH', body: JSON.stringify(data) });
export const adminBanear = (id) =>
  api(`/admin/usuarios/${id}/banear`, { method: 'PATCH' });
export const adminDesbanear = (id) =>
  api(`/admin/usuarios/${id}/desbanear`, { method: 'PATCH' });
export const adminEliminar = (id) =>
  api(`/admin/usuarios/${id}`, { method: 'DELETE' });

// Inventario / productos CRUD
export const crearProducto = (data) =>
  api('/productos', { method: 'POST', body: JSON.stringify(data) });
export const actualizarProducto = (id, data) =>
  api(`/productos/${id}`, { method: 'PATCH', body: JSON.stringify(data) });
export const actualizarStock = (id, stock, stock_minimo) =>
  api(`/productos/${id}/stock`, {
    method: 'PATCH',
    body: JSON.stringify({ stock, stock_minimo }),
  });

export const fmt = (n) => '$' + n.toLocaleString('es-CL');

export { ApiError };
