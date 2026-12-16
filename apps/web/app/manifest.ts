import type {MetadataRoute} from 'next';

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: 'J.A.R.V.I.S.',
    short_name: 'JARVIS',
    description: 'Central de comando do JARVIS',
    start_url: '/',
    display: 'standalone',
    background_color: '#020611',
    theme_color: '#020611',
    icons: [{src: '/icon.svg', sizes: 'any', type: 'image/svg+xml'}],
  };
}
