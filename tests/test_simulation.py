import json

import pytest

from app.config.plotter_config import PlotterConfig, load_config
from app.core.test_figure import build_test_figure
from app.core.toolpath import Toolpath
from app.plotter.commands import CommandBuilder
from app.plotter.runner import JobRunner
from app.plotter.simulator import SimulatorTransport


def make_runner():
    builder = CommandBuilder(PlotterConfig())
    transport = SimulatorTransport(speed_factor=0)
    transport.connect()
    return builder, JobRunner(transport, builder.pen_up())


def test_full_job_runs():
    builder, runner = make_runner()
    commands = builder.job(build_test_figure())
    sent = []
    assert runner.run(commands, lambda i, n, c, r: sent.append(c.line))
    assert sent == [c.line for c in commands]


def test_stop_lifts_pen():
    builder, runner = make_runner()
    sent = []

    def on_step(i, n, command, response):
        sent.append(command)
        if command.pen_down:
            runner.stop()

    assert not runner.run(builder.job(build_test_figure()), on_step)
    assert sent[-1].pen_down is False


def test_out_of_bounds_rejected_before_sending():
    builder, _ = make_runner()
    with pytest.raises(ValueError):
        builder.job(Toolpath("bad", [[(0, 0), (500, 0)]]))


def test_bad_config_is_not_overwritten(tmp_path):
    path = tmp_path / "plotter.json"
    path.write_text(json.dumps({"motion": {"draw_feed": 0}}), encoding="utf-8")
    config, warning = load_config(path)
    assert warning and config.motion.draw_feed > 0
    assert json.loads(path.read_text(encoding="utf-8"))["motion"]["draw_feed"] == 0
