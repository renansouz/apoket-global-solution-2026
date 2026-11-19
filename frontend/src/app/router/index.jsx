import { createBrowserRouter } from 'react-router-dom';
import AppLayout from '../layouts/AppLayout.jsx';
import PlaceholderPage from '../pages/PlaceholderPage.jsx';
import CitizenPage from '../../features/citizen/CitizenPage.jsx';
import AboutPage from '../../features/methodology/AboutPage.jsx';
import MethodologyPage from '../../features/methodology/MethodologyPage.jsx';
import PrivacyPage from '../../features/methodology/PrivacyPage.jsx';
import WorkspacePage from '../../features/workspace/WorkspacePage.jsx';

export const router = createBrowserRouter([
  {
    // A landing fica fora do AppLayout (header próprio) e só é baixada quando a rota abre.
    path: '/',
    lazy: async () => {
      const { default: Component } = await import('../../features/landing/LandingPage.jsx');
      return { Component, HydrateFallback: () => null };
    },
  },
  {
    element: <AppLayout />,
    children: [
      { path: '/workspace', element: <WorkspacePage /> },
      { path: '/participar', element: <CitizenPage /> },
      { path: '/metodologia', element: <MethodologyPage /> },
      { path: '/privacidade', element: <PrivacyPage /> },
      { path: '/sobre', element: <AboutPage /> },
      {
        path: '*',
        element: <PlaceholderPage title="Página não encontrada" notFound />,
      },
    ],
  },
]);
