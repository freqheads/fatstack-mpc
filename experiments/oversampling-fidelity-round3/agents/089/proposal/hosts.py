"""Lazy Pedalboard loading and explicit interleaved float32 renderer transport."""
from pathlib import Path
import subprocess


def load_plugin(path, **kwargs):
    """Load through the optional host backend without importing it for WAV-only work."""
    from pedalboard import load_plugin as load
    return load(str(path), **kwargs)


class RenderTransportError(RuntimeError):
    """Opt-in transport failure with JSON-safe diagnostics; no audio is retained."""
    def __init__(self, receipt):
        self.receipt = receipt
        super().__init__(receipt['message'])


def render_float32(command, source, *, capture_stderr=False, structured_errors=False):
    """Run an external renderer using stereo interleaved little-endian float32 I/O.

    source is (frames, 2). command already contains the consumer-specific control
    arguments. Validate byte count and finite samples; do not normalize, align,
    compensate latency, or mix stderr into the binary stdout stream.
    """
    import numpy as np
    if not isinstance(structured_errors, bool):
        raise TypeError("structured_errors must be bool")
    def fail(stage, message, *, run=None, exc=None):
        if not structured_errors:
            if exc is not None:
                raise exc
            raise ValueError(message)
        stderr = getattr(run if run is not None else exc, 'stderr', None)
        raise RenderTransportError(dict(status='failed', stage=stage, message=message,
            command=[str(v) for v in command], returncode=getattr(run if run is not None else exc, 'returncode', None),
            expected_bytes=int(source.size * 4), actual_bytes=len(run.stdout) if run is not None else None,
            stderr=stderr.decode(errors='replace') if isinstance(stderr, bytes) else stderr,
            stderr_unavailable_reason='No child diagnostic exists' if stderr is None else None)) from exc
    if not isinstance(capture_stderr, bool):
        raise TypeError("capture_stderr must be bool")
    source = np.asarray(source)
    if source.ndim != 2 or source.shape[1] != 2 or not len(source) or not np.isfinite(source).all():
        fail('input', 'Expected nonempty finite stereo input')
    options = dict(input=source.astype('<f4').tobytes(), stdout=subprocess.PIPE, check=True)
    if capture_stderr or structured_errors:
        options['stderr'] = subprocess.PIPE
    try:
        run = subprocess.run([str(arg) for arg in command], **options)
    except subprocess.CalledProcessError as exc:
        fail('exit', str(exc), exc=exc)
    except OSError as exc:
        fail('spawn', str(exc), exc=exc)
    raw = run.stdout
    if len(raw) != source.size * 4:
        fail('length', 'Invalid candidate output length', run=run)
    audio = np.frombuffer(raw, dtype='<f4').reshape(source.shape)
    if not np.isfinite(audio).all():
        fail('nonfinite', 'Invalid candidate output', run=run)
    return audio


def apply_controls(plugin, controls, *, numeric_atol=1e-6):
    """Set an explicit control map, then return JSON-safe physical-unit readbacks.

    All requested controls are set before any readback is accepted, so coupled
    controls cannot silently invalidate an earlier check. Names, units, enum
    strings and tolerance come from the caller. Host wrapper objects are
    converted according to the requested bool/string/numeric type.
    """
    import math
    if not isinstance(controls, dict) or not math.isfinite(numeric_atol) or numeric_atol < 0:
        raise ValueError('Provide a control object and finite nonnegative tolerance')
    for name, value in controls.items():
        if name not in plugin.parameters:
            raise ValueError('Unknown parameter: ' + name)
        scalar = isinstance(value, (bool, str, int, float))
        nonfinite = isinstance(value, (int, float)) and not math.isfinite(value)
        if not scalar or nonfinite:
            raise ValueError('Controls must contain finite JSON scalars')
    for name, value in controls.items():
        setattr(plugin, name, value)
    applied = {}
    for name, requested in controls.items():
        actual = getattr(plugin, name)
        if isinstance(requested, bool):
            actual = bool(actual)
            accepted = actual == requested
        elif isinstance(requested, str):
            actual = str(actual)
            accepted = actual == requested
        else:
            actual = float(actual)
            accepted = math.isfinite(actual) and math.isclose(actual, requested, abs_tol=numeric_atol, rel_tol=0)
        if not accepted:
            raise ValueError(f'{name}: requested {requested!r}, read back {actual!r}')
        applied[name] = actual
    return applied
