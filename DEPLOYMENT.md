# Deployment status

The project is deployable as a static Cloudflare Pages site, but publication and
portfolio edits are deliberately withheld. The user requested deployment only
if the project proved significant. The proposed heuristic did not improve on
the adaptive baseline in the primary comparison and failed to generalize to
unseen mixed noise. It should not be represented as a novel research result.

The existing public portfolio and its existing neural-decoder lab remain at:
- https://vivek-kumar-portfolio.pages.dev/
- https://vivek-kumar-portfolio.pages.dev/qec/

Those pre-existing pages are not this new drift study and are not evidence that
this study has been published. No Cloudflare upload or production change was made.

## Prepared release

`web/` contains the static site, compact evidence and downloadable source. Serve
it locally using the README command. `qec-drift-web.zip` is a standalone Pages
upload archive with `index.html` at its root. It must NOT be uploaded as the root
of the existing portfolio, since that would replace the portfolio.

If the user later explicitly chooses publication as an engineering/negative-result
case study, stage a full copy of `D:/Mtech Research/vivek-portfolio/dist`, add this
web folder as `qec-drift/`, and add a truthful link to its QEC project entry.
Preserve existing content. Upload the complete staged portfolio to the existing
Pages project and verify the public URL and downloads after success. No new paid
service, server-side secret, or backend compute is needed.

Suggested portfolio wording (not applied):
"QEC Drift Lab: 3.28 million simulated memory experiments comparing causal
adaptive matching decoders under circuit-noise drift. Includes reproducible
code, paired uncertainty estimates and a documented negative result: the
proposed heuristic did not outperform the sliding-window baseline."
