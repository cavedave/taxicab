# What to type into the Zenodo upload form (not uploaded itself)

Copied from the six-one-five record (zenodo.org/records/24863193) where the field carries over; ⟨…⟩ = to decide.

- **Resource type:** Dataset (as for 615)
- **Title:** No sum of two coprime cubes in six ways below 2.5 × 10²³: search code, logs and lists of five-ways
- **Creators:** Curran, David. Affiliations as on 615: University College Dublin; UCD Centre for Cybersecurity and
  Cybercrime Investigation.
- **Description** (agreed 5 Dec 2026; paste as four paragraphs):

  This record contains the code, logs and results of two computer searches for integers n with many representations
  n = x³ + y³ with gcd(x, y) = 1 (x or y may be negative; OEIS A047697). The smallest such n with 2, 3, 4 and 5
  representations are 91, 3,367, 16,776,487 and 506,433,677,359,393; no n with six is known.

  **Exhaustive search.** Every n ≤ 2.5 × 10²³ was searched: none has six coprime representations, so
  A047697(6) > 2.5 × 10²³ (Bernstein's published search, Math. Comp. 70 (2001), covered n < 2.5 × 10¹⁷). There are
  exactly 12 five-ways, Bernstein's two and 10 above the limit of his search, and 1,736 four-ways. Since a cube-free
  number has only coprime representations, it also follows that no cube-free number below 2.5 × 10²³ is a sum of two
  positive cubes in five ways (OEIS A080642). The search ran on a 64-thread CPU up to 10¹⁹ and on RTX 5090 and
  RTX 2080 Ti GPUs above that.

  **Targeted lists (not exhaustive).** A search on elliptic curves found 3,171 five-ways of up to 300 digits and 4,477
  four-ways. Every five-way has exactly five representations, and 3,576 of the four-ways exactly four; the remaining
  901, of 301–2,095 digits, have at least four. None has six.

  **Checking.** The record includes the prime factorisation of every counted number and a verifier that proves the
  factors prime and recounts each number from its factorisation, plus a short script that checks every listed
  representation. See README.md.
- **Role:** Researcher. **ORCID:** 0009-0004-9343-6846 (https://orcid.org/0009-0004-9343-6846); add it to the 615 record too.
- **Version:** v1 (exhaustive to 2.5 × 10²³). The run to 10²⁴ becomes v2 of the same record.
- **Licence:** CC BY 4.0 for the whole record, code included (as for 615; agreed 5 Dec 2026).
- **Language:** English
- **Keywords (suggestion, in the style of 615):**
  sums of two cubes; cabtaxi numbers; taxicab numbers; Diophantine equations; elliptic curves;
  OEIS A047697; exhaustive search; GPU; CUDA
- **References (suggestion):**
  - D. J. Bernstein, "Enumerating solutions to p(a) + q(b) = r(c) + s(d)," Math. Comp. 70 (2001), 389–394.
  - OEIS Foundation, The On-Line Encyclopedia of Integer Sequences, A047697 and A080642.
  - ⟨others from the paper's bibliography⟩
- **Related works:** "is supplement to" the paper, once it has an arXiv ID. "is derived from" / "is
  documented by": the GitHub repository at commit ⟨hash⟩.
- **DOI:** "Reserve DOI" before publishing; put it in the paper.

## Files (one record, two folders)

- `README.md`, `SHA256SUMS`
- `exhaustive/`: GPU and CPU search code, run logs, the catalogue
- `elliptic_curve/`: the two generated lists, factorisations, the curve-search and counting code
- `check/`: `check_lists.py`, `verify_counts.py`, `mitm.c`
