import { createRoot } from 'react-dom/client';
import { GuidancePage } from './guidance-page';
import { look } from './page-look';
import '../knowledge_graph/explorer.css';

// main.tsx imports only components, so Vite swaps a changed module in below them and never runs this file twice: a
// second createRoot on the same element leaves two roots removing each other's nodes.
look.wearKept();

createRoot(document.getElementById('root')!).render(<GuidancePage />);
