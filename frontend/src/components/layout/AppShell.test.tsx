import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes, Link } from 'react-router-dom';
import { StrictMode } from 'react';
import { AppShell } from './AppShell';

function renderApp() {
  return render(
    <StrictMode>
      <MemoryRouter initialEntries={['/']}>
        <Routes>
          <Route element={<AppShell />}>
            <Route
              index
              element={
                <>
                  <h1>Home</h1>
                  <Link to="/next">Go next</Link>
                </>
              }
            />
            <Route path="next" element={<h1>Next page</h1>} />
          </Route>
        </Routes>
      </MemoryRouter>
    </StrictMode>,
  );
}

describe('AppShell focus management', () => {
  it('does not focus the heading on first load, so the skip link is the first tab stop', async () => {
    renderApp();
    expect(screen.getByRole('heading', { name: 'Home' })).not.toHaveFocus();
    expect(document.body).toHaveFocus();
    await userEvent.tab();
    expect(screen.getByRole('link', { name: 'Skip to main content' })).toHaveFocus();
    await userEvent.tab();
    expect(screen.getByRole('link', { name: 'SCAMTRACE home' })).toHaveFocus();
  });

  it('moves focus to the new heading after an in-app route change', async () => {
    renderApp();
    await userEvent.click(screen.getByRole('link', { name: 'Go next' }));
    const heading = await screen.findByRole('heading', { name: 'Next page' });
    // Focus moves after a frame, so a closing mobile menu cannot steal it back.
    await waitFor(() => expect(heading).toHaveFocus());
  });
});
