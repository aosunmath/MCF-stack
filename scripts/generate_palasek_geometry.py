"""Sample Palasek's published Fourier polynomials and check the rendered geometry."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from generate_soliton_geometry import OUT, svg

SOURCE = {
    'nonrotational': ('existence/ubar_T250.json', '2d18bb2ec3276ef0db121a767498e854869f0b49e472d03f210860a31dce04f5'),
    'rotational': ('rot/ubar_T500.json', '530118ccac83597594b23345a97aeff9d6314a3b495ca8853c612fb5b4144cfe'),
}
REVISION = '48a959f1892b964eacb0eca66deee407888b1c4a'
MESH_SHAPE = (72, 72)
FIRST_TIME = -1.5
ENTROPY_INTERVALS = {
    'nonrotational': (1.8525673197, 1.8525795254),
    'rotational': (1.85121667167, 1.85121667169),
}


def coefficients(root, kind):
    path, digest = SOURCE[kind]
    payload = (root / path).read_bytes()
    if sha256(payload).hexdigest() != digest:
        raise ValueError(f'Unexpected SHA-256 for {path}')
    data = json.loads(payload)
    modes = [*data['z'], *data['w']]
    matrix = np.zeros((3, 1 + max(p for p, _, _ in modes), 1 + max(n for _, n, _ in modes)))
    for p, n, value in data['z']:
        matrix[0, p, n] = float.fromhex(value)
        matrix[1, p, n] = float.fromhex(value) if p % 3 == 1 else -float.fromhex(value)
    for p, n, value in data['w']:
        matrix[2, p, n] = float.fromhex(value)
    return matrix, float.fromhex(data['sigma_bar_hex']), len(modes)


def evaluate(matrix, u, v, du=0, dv=0):
    """Use the published cosine/sine parity and differentiate termwise on the grid."""
    p = np.arange(matrix.shape[1])
    n = np.arange(matrix.shape[2])

    def basis(angles, frequencies, derivative, odd):
        phase = np.outer(angles, frequencies) + (derivative - odd) * np.pi / 2
        return np.cos(phase) * frequencies**derivative

    return np.stack([
        basis(u, p, du, component == 1) @ field @ basis(v, n, dv, component == 2).T
        for component, field in enumerate(matrix)
    ], axis=-1)


def angles(count):
    return np.linspace(0, 2 * np.pi, count, endpoint=False)


def mesh(matrix, shape):
    rows, columns = shape
    points = evaluate(matrix, angles(rows), angles(columns)).reshape(-1, 3)
    faces = []
    for i in range(rows):
        for j in range(columns):
            a = i * columns + j
            b = ((i + 1) % rows) * columns + j
            c = ((i + 1) % rows) * columns + (j + 1) % columns
            d = i * columns + (j + 1) % columns
            faces.extend(([a, b, c], [a, c, d]))
    edges = Counter(tuple(sorted((face[j], face[(j + 1) % 3]))) for face in faces for j in range(3))
    a, b, c = points[np.array(faces)].transpose(1, 0, 2)
    if set(edges.values()) != {2} or len(points) - len(edges) + len(faces) != 0:
        raise ValueError('Expected a closed periodic torus mesh')
    if np.min(np.linalg.norm(np.cross(b - a, c - a), axis=-1)) < 1e-8:
        raise ValueError('Degenerate triangle in torus mesh')
    return points, faces


def audit_grid(matrix, sigma, count):
    grid = angles(count)
    x = evaluate(matrix, grid, grid)
    xu = evaluate(matrix, grid, grid, du=1)
    xv = evaluate(matrix, grid, grid, dv=1)
    cross = np.cross(xu, xv)
    area = np.linalg.norm(cross, axis=-1)
    normal = cross / area[..., None]

    def dot(a, b):
        return np.sum(a * b, axis=-1)

    e, f, g = dot(xu, xu), dot(xu, xv), dot(xv, xv)
    xuu = evaluate(matrix, grid, grid, du=2)
    xuv = evaluate(matrix, grid, grid, du=1, dv=1)
    xvv = evaluate(matrix, grid, grid, dv=2)
    h = -dot(g[..., None] * xuu - 2 * f[..., None] * xuv + e[..., None] * xvv, normal) / area**2
    theta = 2 * np.pi / 3
    rotation = np.array([[np.cos(theta), -np.sin(theta), 0], [np.sin(theta), np.cos(theta), 0], [0, 0, 1]])
    outer_radius = np.linalg.norm(x[:, 0, :2], axis=-1)
    return {
        'grid_per_parameter': count,
        'gaussian_area': float(np.pi * np.mean(area * np.exp(-dot(x, x) / 4))),
        'minimum_area_element': float(np.min(area)),
        'max_shrinker_residual': float(np.max(np.abs(h - dot(x, normal) / 2))),
        'max_conformal_defect': float(max(np.max(np.abs(e - sigma * g)), np.max(np.abs(f)))),
        'max_threefold_rotation_error': float(np.max(np.abs(np.roll(x, -count // 3, axis=0) - x @ rotation.T))),
        'outer_equatorial_radius_range': [float(np.min(outer_radius)), float(np.max(outer_radius))],
    }


def export_mesh(kind, matrix, radius):
    name = f'palasek-{kind}-torus'
    title = 'Threefold-symmetric shrinking torus' if kind == 'nonrotational' else 'Rotational shrinking torus'
    points, faces = mesh(matrix, MESH_SHAPE)
    data = dict(name=name, status='numerical-fourier', description=f'{title} from Palasek’s numerical Fourier polynomial.',
                vertices=np.round(points, 8).tolist(), faces=faces, paths=[],
                view=dict(center=[0, 0, 0], pitch=0.8, radius=radius, seamWidth=0.5),
                dynamic=dict(kind='shrinker-homothety', min=FIRST_TIME, max=-0.01, value=-1))
    (OUT / f'{name}.json').write_text(json.dumps(data, separators=(',', ':')) + '\n')
    fallback, fallback_faces = mesh(matrix, (42, 48))
    svg(name, {**data, 'vertices': np.round(fallback, 8).tolist(), 'faces': fallback_faces})


def export_sections(new, reference):
    colors = {'new': '#006784', 'other': '#a04d23', 'reference': '#626c77'}
    parts = []

    def path(points, origin, scale, color, dash=''):
        x, y = origin
        screen = ' '.join(f'{x + scale*a:.2f},{y - scale*b:.2f}' for a, b in np.vstack((points, points[:1])))
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ''
        parts.append(f'<polyline points="{screen}" fill="none" stroke="{color}" stroke-width="2.1"{dash_attr}/>')

    theta = angles(360)
    for matrix, color, dash in [(reference, colors['reference'], '5 4'), (new, colors['new'], '')]:
        for curve in evaluate(matrix, theta, np.array([0, np.pi])).transpose(1, 0, 2):
            path(curve[:, :2], (164, 200), 27, color, dash)
    for matrix, u, color, dash in [(reference, 0, colors['reference'], '5 4'), (new, 0, colors['new'], ''),
                                  (new, np.pi / 3, colors['other'], '2 3')]:
        curve = evaluate(matrix, np.array([u]), theta)[0]
        meridian = np.column_stack((np.linalg.norm(curve[:, :2], axis=-1), curve[:, 2]))
        path(meridian, (366, 200), 48, color, dash)
    legend = (
        '<path d="M30 367h23" stroke="#006784"/><text x="60" y="371">Threefold torus, 0° meridian</text>'
        '<path d="M325 367h23" stroke="#a04d23" stroke-dasharray="2 3"/><text x="355" y="371">Threefold torus, 60° meridian</text>'
        '<path d="M30 392h23" stroke="#626c77" stroke-dasharray="5 4"/><text x="60" y="396">Rotational reference</text>'
    )
    (OUT / 'palasek-torus-sections.svg').write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 410" role="img" aria-labelledby="title desc">'
        '<title id="title">Numerical sections of Palasek’s two tori</title><desc id="desc">'
        'Equatorial sections and two symmetry-plane meridians of the torus with threefold symmetry, '
        'with the rotational torus shown as a gray dashed curve in both panels.</desc>'
        '<rect width="640" height="410" fill="#f7fafb"/><g font-family="sans-serif" fill="#183f52">'
        '<text x="164" y="32" text-anchor="middle" font-size="18">Horizontal section</text>'
        '<text x="475" y="32" text-anchor="middle" font-size="18">Meridian sections</text>'
        '<path d="M35 200h256M164 67v266M362 200h244M366 107v185M218 196v8M272 196v8M462 196v8M558 196v8" fill="none" stroke="#d2dfe5"/>'
        '<g font-size="14"><text x="285" y="217">x₁</text><text x="170" y="72">x₂</text>'
        '<text x="605" y="217">r</text><text x="371" y="117">x₃</text>'
        '<text x="214" y="220">2</text><text x="268" y="220">4</text><text x="458" y="220">2</text><text x="554" y="220">4</text>' + legend + '</g></g>'
        + ''.join(parts) + '</svg>\n'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path, help='Path to the data directory in Palasek’s public repository')
    args = parser.parse_args()
    matrices = {}
    audit = {'source_revision': REVISION, 'mesh_shape': list(MESH_SHAPE), 'cases': {}}
    max_radius = 0
    for kind, (path, digest) in SOURCE.items():
        matrix, sigma, modes = coefficients(args.data, kind)
        matrices[kind] = matrix
        coarse, fine = (audit_grid(matrix, sigma, size) for size in (192, 384))
        lower, upper = ENTROPY_INTERVALS[kind]
        change = abs(coarse['gaussian_area'] - fine['gaussian_area'])
        if not lower <= fine['gaussian_area'] <= upper or change > 1e-10:
            raise ValueError(f'Gaussian quadrature disagrees with source for {kind}')
        if max(fine[k] for k in ('max_shrinker_residual', 'max_threefold_rotation_error', 'max_conformal_defect')) > 1e-7:
            raise ValueError(f'Geometry check failed for {kind}')
        low_radius, high_radius = fine['outer_equatorial_radius_range']
        if (high_radius - low_radius > 0.1) != (kind == 'nonrotational'):
            raise ValueError(f'Equatorial shape check failed for {kind}')
        audit['cases'][kind] = dict(input=path, sha256=digest, modes=modes, sigma=sigma,
                                    coarse=coarse, fine=fine, gaussian_area_change=change)
        max_radius = max(max_radius, float(np.max(np.linalg.norm(mesh(matrix, MESH_SHAPE)[0], axis=-1))))
    radius = round(max_radius * np.sqrt(-FIRST_TIME), 8)
    for kind, matrix in matrices.items():
        export_mesh(kind, matrix, radius)
    export_sections(matrices['nonrotational'], matrices['rotational'])
    (OUT / 'palasek-tori-audit.json').write_text(json.dumps(audit, indent=2) + '\n')


if __name__ == '__main__':
    main()
