import { Component, type ErrorInfo, type ReactNode } from 'react';

type PaneErrorBoundaryProps = { title: string; failed: (failure: string, context: string) => void; children: ReactNode };

// A pane whose UI stops drawing says so in its own place, so the panel and the other panes stay. What stopped it goes to
// the chat too, so the person sees it there and not only on the page.
export class PaneErrorBoundary extends Component<PaneErrorBoundaryProps, { error: string }> {
  state = { error: '' };

  static getDerivedStateFromError(error: Error) {
    return { error: error.message };
  }

  componentDidCatch(error: Error, rendering: ErrorInfo) {
    this.props.failed(`The ${this.props.title} pane stopped rendering: ${error.message}`, `Rendering the ${this.props.title} pane:${rendering.componentStack ?? ''}`);
  }

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div className="scan-error empty-state">
        <p>The {this.props.title} pane stopped rendering.</p>
        <pre>{this.state.error}</pre>
      </div>
    );
  }
}
