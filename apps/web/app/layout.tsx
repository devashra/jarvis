import type {Metadata, Viewport} from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'J.A.R.V.I.S. — Central de Comando',
  description: 'Interface de comando do JARVIS',
  appleWebApp: {capable: true, title: 'JARVIS', statusBarStyle: 'black-translucent'},
};

export const viewport: Viewport = {themeColor: '#020611', width: 'device-width', initialScale: 1, viewportFit: 'cover'};

export default function RootLayout({children}: {children: React.ReactNode}) {
  return (
    <html lang="pt-BR">
      <body className="min-h-dvh antialiased">{children}</body>
    </html>
  );
}
