import { describe, it, expect } from 'vitest'
import { pct, short, label } from './format.js'

describe('format helpers', () => {
  it('formats percentages', () => { expect(pct(0.9512)).toBe('95.1%'); expect(pct(null)).toBe('—') })
  it('shortens hashes', () => { expect(short('a'.repeat(64))).toBe('aaaaaaaa…aaaaaa') })
  it('prettifies labels', () => { expect(label('warm_water_shake')).toBe('Warm water shake') })
})
