// Writes the field list and rule cards to JSON so the Python workbook builder uses the same definitions as the app.
import fs from 'node:fs';
import { PLAYER_FIELDS, CLUB_FIELDS } from '../src/validation/schema.js';
import { RULES, AUDIT_RULES, card } from '../src/engine/rules.js';
const out = {
  playerFields: PLAYER_FIELDS.map(({ key, header, required, hint }) => ({ key, header, required, hint: hint || '' })),
  clubFields: CLUB_FIELDS.map(({ key, header, required }) => ({ key, header, required })),
  rules: [...RULES, ...AUDIT_RULES].map(card),
};
fs.writeFileSync(new URL('../data/meta.json', import.meta.url), JSON.stringify(out, null, 1));
console.log(`fields ${out.playerFields.length}, rules ${out.rules.length}`);
