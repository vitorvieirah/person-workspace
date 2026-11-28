import { Routes, Route } from 'react-router-dom';
import Home from '../pages/Home';
import ProductivityPlaceholder from '../pages/productivity/Placeholder';
import FinancialPlaceholder from '../pages/financial/Placeholder';

function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/productivity/*" element={<ProductivityPlaceholder />} />
      <Route path="/financial/*" element={<FinancialPlaceholder />} />
    </Routes>
  );
}

export default AppRoutes;
