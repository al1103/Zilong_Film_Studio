// Remotion entry for the 150 shotcraft styles (1920x1080, 30 fps).
// Render one: npx remotion render shotcraft/remotion/index.jsx <style-id> out.mp4 --public-dir shotcraft/remotion/public
// The whole set renders on GitHub Actions: .github/workflows/shotcraft-reel.yml, docs/shotcraft-reel.md.
import { registerRoot } from 'remotion';
import { ShotcraftRoot } from './Root.jsx';

registerRoot(ShotcraftRoot);
