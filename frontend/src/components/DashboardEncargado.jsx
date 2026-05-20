import { useState, useEffect } from 'react';
import {
  pedidosSede, cambiarEstadoPedido,
  getProductos, actualizarStock, actualizarProducto, crearProducto,
  getUser, clearAuth, fmt,
} from '../lib/api.js';

const G = '#C4A97D', D = '#1B1916', M = '#A89B8C', B = '#F0EBE4';

const ESTADO_LABEL = {
  pendiente: { label: 'Pendiente', color: '#F57C00', bg: '#FFF3E0' },
  confirmado: { label: 'Confirmado', color: '#1976D2', bg: '#E3F2FD' },
  en_preparacion: { label: 'En preparación', color: '#7B1FA2', bg: '#F3E5F5' },
  listo: { label: 'Listo', color: '#388E3C', bg: '#E8F5E9' },
  entregado: { label: 'Entregado', color: '#5D4037', bg: '#EFEBE9' },
  cancelado: { label: 'Cancelado', color: '#C62828', bg: '#FFEBEE' },
};

export default function DashboardEncargado() {
  const [user, setUser] = useState(null);
  const [tab, setTab] = useState('pedidos');
  const [pedidos, setPedidos] = useState([]);
  const [productos, setProductos] = useState([]);
  const [filtroEstado, setFiltroEstado] = useState('');
  const [error, setError] = useState(null);
  const [editStock, setEditStock] = useState({});

  useEffect(() => {
    const u = getUser();
    if (!u || (u.rol !== 'encargado' && u.rol !== 'admin')) {
      window.location.href = '/login';
      return;
    }
    setUser(u);
    cargarPedidos();
    cargarProductos();
    const interval = setInterval(cargarPedidos, 8000);
    return () => clearInterval(interval);
  }, []);

  const cargarPedidos = () => pedidosSede().then(setPedidos).catch(e => setError(e.message));
  const cargarProductos = () => getProductos().then(setProductos).catch(e => setError(e.message));

  const cambiarEstado = async (id, accion) => {
    try {
      await cambiarEstadoPedido(id, accion);
      cargarPedidos();
    } catch (e) {
      alert(e.message);
    }
  };

  const guardarStock = async (id, stock) => {
    try {
      await actualizarStock(id, parseInt(stock));
      cargarProductos();
      setEditStock(prev => { const n = {...prev}; delete n[id]; return n; });
    } catch (e) {
      alert(e.message);
    }
  };

  const logout = () => { clearAuth(); window.location.href = '/login'; };

  const pedidosFiltrados = filtroEstado ? pedidos.filter(p => p.estado === filtroEstado) : pedidos;

  if (!user) return null;

  return (
    <div className="app-shell wide" style={{ maxWidth: 1200 }}>
      <div className="app-header" style={{ padding: '14px 24px' }}>
        <div>
          <div className="brand">PANEL ENCARGADO</div>
          <div className="name">La Leña Restaurante</div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <div style={{ color: G, fontSize: 12, textAlign: 'right' }}>
            <div style={{ fontWeight: 600 }}>{user.nombre}</div>
            <div style={{ fontSize: 10, color: M }}>{user.rol}</div>
          </div>
          <button onClick={logout} className="btn-ghost" style={{ padding: '6px 14px', fontSize: 11 }}>Cerrar sesión</button>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', background: '#FFF', borderBottom: `1px solid ${B}` }}>
        {[
          ['pedidos', '📋 Pedidos', pedidos.filter(p => p.estado === 'pendiente').length],
          ['inventario', '📦 Inventario', null],
        ].map(([id, label, badge]) => (
          <button key={id} onClick={() => setTab(id)}
            style={{ padding: '14px 24px', background: 'none', border: 'none', borderBottom: tab === id ? `3px solid ${G}` : '3px solid transparent', cursor: 'pointer', color: tab === id ? D : M, fontWeight: tab === id ? 700 : 500, fontSize: 13, display: 'flex', alignItems: 'center', gap: 8 }}>
            {label}
            {badge > 0 && <span style={{ background: '#E85D3A', color: '#fff', borderRadius: 10, padding: '2px 8px', fontSize: 10, fontWeight: 700 }}>{badge}</span>}
          </button>
        ))}
      </div>

      <div style={{ flex: 1, overflow: 'auto', padding: 24, background: '#FAFAFA' }}>
        {/* PEDIDOS */}
        {tab === 'pedidos' && (
          <>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18 }}>
              <h2 style={{ fontFamily: "'Playfair Display',serif", fontSize: 22 }}>Pedidos de la sede</h2>
              <select value={filtroEstado} onChange={e => setFiltroEstado(e.target.value)} className="input" style={{ width: 200 }}>
                <option value="">Todos los estados</option>
                {Object.entries(ESTADO_LABEL).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
              </select>
            </div>

            {pedidosFiltrados.length === 0 && (
              <div style={{ textAlign: 'center', padding: 40, color: M }}>No hay pedidos</div>
            )}

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(340px, 1fr))', gap: 14 }}>
              {pedidosFiltrados.map(p => {
                const est = ESTADO_LABEL[p.estado] || { label: p.estado, color: M, bg: '#F0F0F0' };
                return (
                  <div key={p.id} className="card">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 10 }}>
                      <div>
                        <div style={{ fontWeight: 700, fontSize: 15 }}>Pedido #{p.id}</div>
                        <div style={{ fontSize: 10, color: M }}>{new Date(p.created_at).toLocaleString('es-CL')}</div>
                      </div>
                      <span style={{ background: est.bg, color: est.color, padding: '4px 10px', borderRadius: 12, fontSize: 10, fontWeight: 700 }}>{est.label}</span>
                    </div>

                    <div style={{ padding: '10px 0', borderTop: `1px solid ${B}`, borderBottom: `1px solid ${B}` }}>
                      {p.items.map(it => {
                        const prod = productos.find(pr => pr.id === it.producto_id);
                        return (
                          <div key={it.id} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, padding: '3px 0' }}>
                            <span>{prod?.imagen} {prod?.nombre || `Producto #${it.producto_id}`} × {it.cantidad}</span>
                            <span style={{ fontWeight: 600 }}>{fmt(it.precio_unitario * it.cantidad)}</span>
                          </div>
                        );
                      })}
                    </div>
                    <div style={{ padding: '10px 0', display: 'flex', justifyContent: 'space-between', fontWeight: 700 }}>
                      <span>Total</span><span style={{ color: G }}>{fmt(p.total)}</span>
                    </div>

                    {/* Acciones según estado */}
                    <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                      {p.estado === 'pendiente' && (
                        <>
                          <button onClick={() => cambiarEstado(p.id, 'confirmar')} className="btn-gold" style={{ padding: '8px 12px', fontSize: 11, flex: 1 }}>Confirmar</button>
                          <button onClick={() => confirm('¿Cancelar pedido? Se devolverá el stock.') && cambiarEstado(p.id, 'cancelar')} style={{ padding: '8px 12px', fontSize: 11, background: '#FFEBEE', color: '#C62828', border: 'none', borderRadius: 8, cursor: 'pointer', fontWeight: 600 }}>Cancelar</button>
                        </>
                      )}
                      {p.estado === 'confirmado' && (
                        <button onClick={() => cambiarEstado(p.id, 'preparar')} className="btn-gold" style={{ padding: '8px 12px', fontSize: 11, flex: 1 }}>Iniciar preparación</button>
                      )}
                      {p.estado === 'en_preparacion' && (
                        <button onClick={() => cambiarEstado(p.id, 'listo')} className="btn-gold" style={{ padding: '8px 12px', fontSize: 11, flex: 1 }}>Marcar listo</button>
                      )}
                      {p.estado === 'listo' && (
                        <button onClick={() => cambiarEstado(p.id, 'entregar')} className="btn-dark" style={{ padding: '8px 12px', fontSize: 11, flex: 1 }}>Entregar</button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </>
        )}

        {/* INVENTARIO */}
        {tab === 'inventario' && (
          <>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18 }}>
              <h2 style={{ fontFamily: "'Playfair Display',serif", fontSize: 22 }}>Inventario</h2>
            </div>

            <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
                <thead style={{ background: '#FFF8F0' }}>
                  <tr>
                    <th style={{ padding: 12, textAlign: 'left', fontSize: 11, color: M }}>PRODUCTO</th>
                    <th style={{ padding: 12, textAlign: 'left', fontSize: 11, color: M }}>CATEGORÍA</th>
                    <th style={{ padding: 12, textAlign: 'right', fontSize: 11, color: M }}>PRECIO</th>
                    <th style={{ padding: 12, textAlign: 'center', fontSize: 11, color: M }}>STOCK</th>
                    <th style={{ padding: 12, textAlign: 'center', fontSize: 11, color: M }}>ESTADO</th>
                    <th style={{ padding: 12, textAlign: 'center', fontSize: 11, color: M }}>ACCIONES</th>
                  </tr>
                </thead>
                <tbody>
                  {productos.map(p => {
                    const stock = p.inventario?.stock ?? 0;
                    const low = stock <= (p.inventario?.stock_minimo ?? 5);
                    const editing = editStock[p.id] !== undefined;
                    return (
                      <tr key={p.id} style={{ borderTop: `1px solid ${B}` }}>
                        <td style={{ padding: 12 }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                            <span style={{ fontSize: 20 }}>{p.imagen}</span>
                            <div>
                              <div style={{ fontWeight: 600 }}>{p.nombre}</div>
                              <div style={{ fontSize: 10, color: M }}>{p.descripcion}</div>
                            </div>
                          </div>
                        </td>
                        <td style={{ padding: 12, fontSize: 12 }}>{p.categoria}</td>
                        <td style={{ padding: 12, textAlign: 'right', fontWeight: 600, color: G }}>{fmt(p.precio)}</td>
                        <td style={{ padding: 12, textAlign: 'center' }}>
                          {editing ? (
                            <div style={{ display: 'flex', gap: 4, justifyContent: 'center' }}>
                              <input
                                type="number"
                                value={editStock[p.id]}
                                onChange={e => setEditStock({...editStock, [p.id]: e.target.value})}
                                style={{ width: 70, padding: 4, borderRadius: 6, border: `1px solid ${G}` }}
                                autoFocus
                              />
                              <button onClick={() => guardarStock(p.id, editStock[p.id])} style={{ background: G, color: '#fff', border: 'none', borderRadius: 6, padding: '4px 8px', cursor: 'pointer', fontSize: 11 }}>✓</button>
                              <button onClick={() => setEditStock(prev => { const n = {...prev}; delete n[p.id]; return n; })} style={{ background: '#FFEBEE', color: '#C62828', border: 'none', borderRadius: 6, padding: '4px 8px', cursor: 'pointer', fontSize: 11 }}>✕</button>
                            </div>
                          ) : (
                            <span style={{ fontWeight: 700, color: low ? '#C62828' : D }}>{stock}</span>
                          )}
                        </td>
                        <td style={{ padding: 12, textAlign: 'center' }}>
                          {!p.activo ? (
                            <span style={{ background: '#FFEBEE', color: '#C62828', padding: '3px 8px', borderRadius: 10, fontSize: 10, fontWeight: 600 }}>Inactivo</span>
                          ) : low ? (
                            <span style={{ background: '#FFF3E0', color: '#F57C00', padding: '3px 8px', borderRadius: 10, fontSize: 10, fontWeight: 600 }}>Stock bajo</span>
                          ) : (
                            <span style={{ background: '#E8F5E9', color: '#2E7D32', padding: '3px 8px', borderRadius: 10, fontSize: 10, fontWeight: 600 }}>OK</span>
                          )}
                        </td>
                        <td style={{ padding: 12, textAlign: 'center' }}>
                          <button onClick={() => setEditStock({...editStock, [p.id]: stock})} style={{ background: 'none', border: `1px solid ${G}`, color: G, padding: '4px 10px', borderRadius: 6, cursor: 'pointer', fontSize: 11, marginRight: 4 }}>Editar stock</button>
                          <button onClick={async () => {
                            try {
                              await actualizarProducto(p.id, { activo: !p.activo });
                              cargarProductos();
                            } catch (e) { alert(e.message); }
                          }} style={{ background: p.activo ? '#FFEBEE' : '#E8F5E9', color: p.activo ? '#C62828' : '#2E7D32', border: 'none', padding: '4px 10px', borderRadius: 6, cursor: 'pointer', fontSize: 11 }}>
                            {p.activo ? 'Desactivar' : 'Activar'}
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
