"""Offline regression tests for price-cache writes."""
import ast
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from typing import List
import unittest
from unittest.mock import Mock

SOURCE = Path(__file__).resolve().parents[1] / "src/data/price_loader.py"


def load_fetcher(frame):
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    cls = next(node for node in tree.body
               if isinstance(node, ast.ClassDef) and node.name == "PriceFetcher")
    download = Mock(return_value=frame)
    namespace = {"Path": Path, "List": List, "pd": SimpleNamespace(DataFrame=object),
                 "yf": SimpleNamespace(download=download), "log": Mock()}
    exec(compile(ast.Module(body=[cls], type_ignores=[]), str(SOURCE), "exec"), namespace)
    return namespace["PriceFetcher"], download


class TestPriceFetcher(unittest.TestCase):
    def test_empty_download_preserves_cache(self):
        frame = Mock(empty=True)
        fetcher, download = load_fetcher(frame)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "prices.parquet"
            path.write_bytes(b"existing cache")
            with self.assertRaisesRegex(ValueError, "no rows or columns"):
                fetcher(path).fetch(["AAPL"])
            self.assertEqual(path.read_bytes(), b"existing cache")
        frame.to_parquet.assert_not_called()
        download.assert_called_once()

    def test_valid_download_writes_and_returns_frame(self):
        frame = Mock(empty=False)
        fetcher, download = load_fetcher(frame)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "prices.parquet"
            self.assertIs(fetcher(path).fetch(["AAPL"], start="2024-01-01"), frame)
            frame.to_parquet.assert_called_once_with(path)
        download.assert_called_once_with(["AAPL"], start="2024-01-01",
                                         group_by="ticker", progress=False)

    def test_download_exception_preserves_cache(self):
        frame = Mock(empty=False)
        fetcher, download = load_fetcher(frame)
        failure = TimeoutError("market data request timed out")
        download.side_effect = failure
        with TemporaryDirectory() as directory:
            path = Path(directory) / "prices.parquet"
            path.write_bytes(b"existing cache")
            with self.assertRaises(TimeoutError) as caught:
                fetcher(path).fetch(["AAPL"])
            self.assertIs(caught.exception, failure)
            self.assertEqual(path.read_bytes(), b"existing cache")
        frame.to_parquet.assert_not_called()
        download.assert_called_once()

    def test_constructor_creates_nested_cache_directory_without_download(self):
        frame = Mock()
        fetcher, download = load_fetcher(frame)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "cache" / "prices.parquet"
            self.assertFalse(path.parent.exists())
            self.assertEqual(fetcher(path).out_path, path)
            self.assertTrue(path.parent.is_dir())
            self.assertFalse(path.exists())
        download.assert_not_called()
        frame.to_parquet.assert_not_called()
