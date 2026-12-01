# Palasek's shrinking tori

The catalogue follows Stan Palasek's [arXiv preprint, version 1](https://arxiv.org/abs/2611.41789v1), submitted on 30 November 2026. Theorems 1.1 and 1.6 establish the threefold-symmetric and rotational constructions, respectively. Theorem 1.3 and Corollaries 1.4–1.5 give the index, nullity, gap and local uniqueness for the threefold torus. The Gaussian-area enclosures come from (5.4) and (7.2), and the entropy identity and embeddedness criterion from Lemma 5.2. Remark 7.6 leaves open the identification of the rotational construction with the tori of Angenent or Drugan–Nguyen. Each construction has a separate reading page and property record.

The interactive figures sample the two finite Fourier polynomials used as approximate zeros in the paper. Section 1.6 describes the earlier numerical continuation experiment. The figures show the resulting shrinker approximations and their homothetic flow. For a time `t < 0`, the model scales the normalized mesh by `sqrt(-t)` about the origin in a fixed viewing frame. The slider covers `-1.5 ≤ t ≤ -0.01`. The comparison drawing uses the horizontal intersections at `v = 0, π` and the symmetry-plane meridians at `u = 0, π/3`, all at `t = -1`. Within either panel both tori use the same scale. The picture uses the original spatial coordinates and new rendering, with no paper figures or solver certificates copied.

## Reproduce the figures

Use NumPy and SciPy as for the other geometry generators. Retrieve [Palasek's public numerical repository at the recorded commit](https://github.com/s-palasek/shrinking_torus/tree/48a959f1892b964eacb0eca66deee407888b1c4a) and run the following from MCF-stack.

```sh
python scripts/generate_palasek_geometry.py /path/to/shrinking_torus/data
```

The generator checks the input SHA-256 digests against the upstream data manifest and reads the authoritative hexadecimal coefficients in `existence/ubar_T250.json` and `rot/ubar_T500.json`. It evaluates all 45,812 and 923 modes, respectively. The first coordinate uses `cos(pu) cos(nv)`. The second uses `sin(pu) cos(nv)` with a sign reversal when `p ≡ 2 (mod 3)`. The third uses `cos(pu) sin(nv)`. The closed meshes use periodic `72 × 72` grids with two triangles per cell. Each mesh has Euler characteristic zero and two incident triangles per edge.

On independent `192 × 192` and `384 × 384` grids, periodic quadrature of the Gaussian integrand given by the Fourier first derivatives agrees to within `3 × 10⁻¹³`. The fine-grid values are approximately `1.852573422551` and `1.851216671682`. The largest sampled absolute shrinker residuals from the first and second derivatives are approximately `2.7 × 10⁻⁸` and `5.0 × 10⁻¹⁴`, respectively. The threefold rotation check is within `2 × 10⁻¹⁴` for both models. The outer equatorial radius varies from about `2.782` to `4.584` for the threefold torus and is approximately constant at `3.315` for the rotational torus. See the [floating-point audit](../site/assets/solitons/palasek-tori-audit.json) for inputs and full results. These are sampled numerical checks of the illustrations. The certified statements come from the paper's Newton–Kantorovich, interval and spectral bounds.

The numerical inputs are credited to Stan Palasek under the [retained MIT notice](../site/assets/solitons/licenses/palasek-shrinking-torus.txt). The [archived supplementary materials](https://doi.org/10.5281/zenodo.24667700) include the full certificate inputs. The repository and Pages edition distribute only the generated visualizations, their audit, and the license notice.
