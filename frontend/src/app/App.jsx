import { RouterProvider } from 'react-router-dom';
import ThemeProvider from './providers/ThemeProvider.jsx';
import { router } from './router/index.jsx';

export default function App() {
  return (
    <ThemeProvider>
      <RouterProvider router={router} />
    </ThemeProvider>
  );
}