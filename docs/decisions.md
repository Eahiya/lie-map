# Decisions

| Phase | Decision | Why |
|---|---|---|
| 0 | GDELT bulk files, not its search API | The API refused every valid query in testing |
| 0 | "Seen" is the archive file's time | The publisher's own date can be wrong |
| 1 | The Pydantic model is the source of the schema; JSON Schema and TypeScript are generated | One definition, no drift. A test checks the JSON Schema is current |
| 1 | One circle per publisher country, sized by article count | We know the country, not the city. Scattered dots would suggest precision we do not have |
| 1 | Each country pulses once, on its first article | The brief asks for no endless blinking |
| 1 | One neutral colour for every circle | Stance is not classified until Phase 2, and colour must carry meaning |
| 1 | The map draws land only, no borders | Avoids taking a side on disputed borders. Revisit in Phase 3 |
| 1 | A publisher with an unclear country is left off the map and counted | A wrong point is worse than a missing one |
| 1 | No `apps/api` yet | Nothing needs a server until Live Investigation in Phase 6 |
