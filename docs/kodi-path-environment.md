# Kodi path-environment and candidate configuration metadata

Owner: `dovi-ko-reverse-eng-c54.19.2`. Two environment passes and one separately
preflighted configuration pass completed on2026-10-18.
**Those three passes performed no playback, Kodi RPC, signal delivery to Kodi or settings change.**
A [later stock trial](kodi-playback-observation.md) consumed the conditional`t07` approval.

## Observations

The reader exported comparison states, not environment values. These fixed
comparison strings define what each `expected` result means:

| Field | Comparison string |02:33:15Z|02:49:16Z|
|---|---|---|---|
|HOME|`/storage`|expected|expected|
|KODI_TEMP|`/storage/.kodi/temp`|expected|expected|
|KODI_DATA|`/storage/.kodi`|absent|absent|
|KODI_HOME, first pass|`/usr/share/kodi`|other|not used|
|KODI_HOME, follow-up|`/usr/share/kodi/`|not used|expected|

`absent` does not supply a default. `other` means unequal to that exact string,
not invalid configuration. The pinned CoreELEC Amlogic-ce
[stock template](https://raw.githubusercontent.com/CoreELEC/CoreELEC/75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af/projects/Amlogic-ce/packages/mediacenter/kodi/config/kodi.conf.in)
includes the trailing slash. The follow-up changed only that comparison literal;
it did not normalize paths or reveal an unknown value. Its result is consistent
with the earlier `other`, but cannot reconstruct the earlier value.

Both passes selected root Kodi PID1013 with the expected executable link and
ignored-SIGPIPE mask. Process, identity, boot and module brackets matched. The
reader compared complete environment bytes twice within each pass before export;
those bytes were neither retained nor hashed. Their equality cannot be independently
recomputed from the comparison states. The passes did not query current player/UI
state or establish that earlier idle observations still apply.

## Scope and limits

`tools/device_identity.py --kodi-launch` requires its own frozen, reviewed preflight.
It reuses bounded process-name discovery and a held PID directory, then reads only
that process's structured `environ` endpoint: two acquisitions, each accepting
<=8191bytes with one overflow witness, <=128 fields. Only HOME/KODI_HOME/KODI_DATA/
KODI_TEMP comparisons leave the collector. Other environment fields, potentially
including credentials, exist transiently in its memory; they are not exported,
logged, hashed or evaluated. Only the new collector's core limit is lowered.
This does not promise secure heap erasure or absence of privileged inspection.

Argument probing was removed after source review found Android priority hooks.
Those two environment passes made no cmdline, arbitrary-address/mem/maps/auxv/fd-table
probe, executable/log/configuration-file/media read, tracing or playback command.

The proc environment area is not current libc `getenv` or Kodi's cached path map.
Candidate initialization uses environment overrides, but portable/profile choices,
path substitutions, addon dispatch and later changes remain unresolved. Matching
strings do not establish directory existence, filesystem type, safe temp contents,
or the physical file Kodi would access. Source also shows subtitle-cache deletion
before player creation; its actual scope still needs review.

The reviewed kernel access chain can fault pages, allocate and take locks. Its
configured GUP-failure path can invoke `vm_ops->access`; `FOLL_ANON` alone does not
exclude that fallback. Actual VMA/resident-code equivalence was not attested. The
review admitted only the bounded structured endpoint, not callback-free access,
arbitrary memory/MMIO inspection, a hard kernel deadline or identical hidden state.

## Evidence and next work

Private `oracle/playback-environment/` holds the first6-record/2201byte pass;
`oracle/kodi-path-followup/` holds the follow-up6-record/2204byte pass, stock-source
provenance, frozen bundles, independent exact reviews, tests and offline verifiers.
Both consumed markers are **never replayable**. Environment follow-up suite:184 tests
passed, including stock-spelling/no-normalization coverage. Neither pass consumes
the playback approval or establishes D1–D3.

## Candidate configuration/temp snapshot

A separately reviewed pass at04:12:52Z returned:

| Fixed candidate | Observed subset |
|---|---|
|`/usr/share/kodi/system/advancedsettings.xml`|241bytes; zero direct pathsubstitution sections/entries|
|`/storage/.kodi/userdata/advancedsettings.xml`|147bytes; zero direct pathsubstitution sections/entries|
|`/storage/.kodi/userdata/profiles.xml`|960bytes; one profile, one exact `special://masterprofile/` directory literal|
|`/storage/.kodi/temp`|Eight names; zero names containing `subtitle` or `vobsub_queue`|

No temp entry was followed or read. These are name matches irrespective of type,
not a reconstruction of Kodi's effective cleanup targets. Raw XML, names and mounts
matched twice according to the collector but were not retained or hashed. Identity,
boot and selected module brackets matched. No current player/UI observation follows.

The initial reader was rejected before execution: content opening before fstat could
invoke a device driver. The corrected reader pins and admits type with O_PATH before
reopening only its held descriptor through verified own procfd, with namespace,
local-filesystem, noatime, signature, bounds and cleanup gates. Unsupported XML
namespaces reject rather than silently disappearing from counts. Source/runtime and
ordinary namespace assumptions remain; this is not a hard kernel deadline guarantee.
Private `oracle/kodi-config-preflight/` retains the6-record/2673byte snapshot, exact
reviews/pins, rejected candidate, regressions and verifier.200 tests passed before
execution. This third marker is also consumed; **never replay**.

No effective cached-map or startup-flag attestation follows. Additional settings may
have loaded earlier; no pathsubstitution section in a later file does not clear them.
Source disposition does not require blanket absence of addons or callbacks: t07
accepts normal configured stock reactions. Concrete redirection into unrelated data,
external-player takeover, competing playback or out-of-scope effects would block.

The later reviewed trial reported owned logical-item/progress → Stop → idle and
software Dolby/video flags0→1→0. It did not attest effective cached mappings or
physical backend identity, cancellation, permanent quiescence, bounded teardown or
D1–D3. No broad log/cmdline/FD/memory or temp-directory RPC probe or menu repair was
needed. A separately approved [combined observation](combined-playback-encline-observation.md)
then captured48 events between active software-flag brackets and reported Stop/idle.
It does not add cached-map attestation. **Next:** source-only interval decomposition;
h6q, t07 and metadata markers are consumed, not replayable.
