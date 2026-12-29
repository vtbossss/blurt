import { columnsIn } from '@/lib/columns';

test('a large screen gets more columns, and they always fit', () => {
  expect(columnsIn(300, 440, 24)).toEqual({ count: 1, width: 300 });
  for (let room = 440; room < 4000; room += 7) {
    const { count, width } = columnsIn(room, 440, 24);
    expect(width).toBeGreaterThanOrEqual(440);
    expect(count * width + (count - 1) * 24).toBeLessThanOrEqual(room);
    // One more would not fit
    expect((count + 1) * 440 + count * 24).toBeGreaterThan(room);
  }
});

test('there are never more columns than things to show', () => {
  expect(columnsIn(4000, 440, 24, 2).count).toBe(2);
  expect(columnsIn(4000, 440, 24, 0).count).toBe(1);
});
