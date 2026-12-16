import {render, screen} from '@testing-library/react';
import {describe, expect, it} from 'vitest';
import VoiceWave from '@/components/VoiceWave';

describe('VoiceWave', () => {
  it('renderiza um canvas acessível', () => {
    render(<VoiceWave bins={null} />);
    expect(screen.getByRole('img', {name: 'Ondas sonoras'})).toBeTruthy();
  });
});
