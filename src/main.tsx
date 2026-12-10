import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App'
import './styles.css'

// Give the fonts a moment so the first paint is in the right type, but never hold the page
// hostage to a slow font server: after 1.2 s we render anyway and the fonts swap in.
Promise.race([
  Promise.all([
    document.fonts.load('600 92px Jost'),
    document.fonts.load('500 14px Manrope'),
    document.fonts.load('400 150px Caveat'),
    document.fonts.load('italic 400 24px "Cormorant Garamond"'),
  ]),
  new Promise((r) => setTimeout(r, 1200)),
]).finally(() =>
  createRoot(document.getElementById('root')!).render(
    <StrictMode>
      <App />
    </StrictMode>,
  ),
)
