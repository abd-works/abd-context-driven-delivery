// What a server mounts to serve the bdd practice's nodes, kept by hand in its web package: the routes of every
// node class of the practice, which the installer lists. Server side only: a browser imports the practice's drawn
// views. An app's server imports this, never the generated files, so a node class added in Python is served with no
// change to any app.
export { BDD_NODE_ROUTES } from './generated/bdd-node-routes'
