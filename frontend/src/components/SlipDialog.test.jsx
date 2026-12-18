import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import SlipDialog from './SlipDialog.jsx';

const habit = { id: 'h1', name: 'No smoking' };

describe('SlipDialog', () => {
  it('logs a normal trigger with no reason', async () => {
    const onPick = vi.fn();
    render(<SlipDialog habit={habit} onPick={onPick} onClose={() => {}} />);
    expect(screen.getByRole('button', { name: 'Log slip' })).toBeDisabled();
    await userEvent.click(screen.getByRole('radio', { name: 'Stress' }));
    await userEvent.click(screen.getByRole('button', { name: 'Log slip' }));
    expect(onPick).toHaveBeenCalledWith('Stress', '');
  });

  it('makes the user write a reason when Other is picked', async () => {
    const onPick = vi.fn();
    render(<SlipDialog habit={habit} onPick={onPick} onClose={() => {}} />);
    await userEvent.click(screen.getByRole('radio', { name: 'Other' }));
    const submit = screen.getByRole('button', { name: 'Log slip' });
    expect(submit).toBeDisabled();
    await userEvent.type(screen.getByLabelText(/What happened/), '  Friend wedding ');
    expect(submit).toBeEnabled();
    await userEvent.click(submit);
    expect(onPick).toHaveBeenCalledWith('Other', 'Friend wedding');
  });
});
