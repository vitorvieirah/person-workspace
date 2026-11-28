import { NavLink } from 'react-router-dom';

function Navbar() {
  const navItems = [
    { to: '/', label: 'Início', end: true },
    { to: '/productivity', label: 'Produtividade' },
    { to: '/financial', label: 'Financeiro' },
  ];

  return (
    <header className="app-header">
      <div className="app-header-inner">
        <div className="app-brand">
          <span className="app-brand-logo">⚙️</span>
          <span className="app-brand-text">Sistema Pessoal</span>
        </div>
        <nav className="app-nav">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `app-nav-link ${isActive ? 'app-nav-link-active' : ''}`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </div>
    </header>
  );
}

export default Navbar;
