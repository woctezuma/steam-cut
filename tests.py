import csv
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pytest

import main


def build_response(
    *,
    ok: bool,
    total_reviews: int = 0,
    status_code: int = 200,
) -> mock.Mock:
    response = mock.Mock()
    response.ok = ok
    response.status_code = status_code
    response.json.return_value = {'query_summary': {'total_reviews': total_reviews}}
    return response


class TestMainMethods(unittest.TestCase):
    @mock.patch.object(main.steamspypi, 'download')
    def test_get_top_app_ids(self, mock_download: mock.Mock) -> None:
        mock_download.return_value = {
            str(1000 + i): {'name': f'app-{i}'} for i in range(100)
        }

        top_100_app_ids = main.get_top_app_ids()
        assert len(top_100_app_ids) == 100

        top_10_app_ids = main.get_top_app_ids(count=10)
        assert top_10_app_ids == [1000 + i for i in range(10)]

    @mock.patch.object(main.time, 'sleep')
    @mock.patch.object(main.requests, 'get')
    def test_download_review_summary(
        self,
        mock_get: mock.Mock,
        mock_sleep: mock.Mock,
    ) -> None:
        mock_get.return_value = build_response(ok=True, total_reviews=42)

        review_summary = main.download_review_summary(
            input_app_ids=[4000],
            verbose=True,
        )

        assert review_summary == {4000: {'steam': 42, 'non_steam_purchase': 42}}
        assert mock_get.call_count == 2
        assert mock_sleep.called

    @mock.patch.object(main.time, 'sleep')
    @mock.patch.object(main.requests, 'get')
    def test_download_review_summary_retries_then_gives_up(
        self,
        mock_get: mock.Mock,
        mock_sleep: mock.Mock,
    ) -> None:
        mock_get.return_value = build_response(ok=False, status_code=500)

        review_summary = main.download_review_summary(input_app_ids=[4000])

        assert review_summary == {4000: {'steam': -1, 'non_steam_purchase': -1}}
        assert mock_get.call_count == 2 * main.MAX_REQUEST_ATTEMPTS
        assert mock_sleep.called

    @mock.patch.object(main.time, 'sleep')
    @mock.patch.object(main.requests, 'get')
    def test_download_review_summary_handles_request_errors(
        self,
        mock_get: mock.Mock,
        mock_sleep: mock.Mock,
    ) -> None:
        mock_get.side_effect = main.requests.RequestException('boom')

        review_summary = main.download_review_summary(input_app_ids=[4000])

        assert review_summary == {4000: {'steam': -1, 'non_steam_purchase': -1}}
        assert mock_get.call_count == 2 * main.MAX_REQUEST_ATTEMPTS
        assert mock_sleep.called

    def test_write_review_summary_to_csv(self) -> None:
        review_summary = {4000: {'steam': 1, 'non_steam_purchase': 2}}

        with tempfile.TemporaryDirectory() as tmp_dir:
            output_path = str(Path(tmp_dir) / 'output.csv')
            main.write_review_summary_to_csv(review_summary, output_path)
            with Path(output_path).open(newline='') as csv_file:
                rows = list(csv.reader(csv_file))

        assert rows == [['AppID', 'Steam', 'Non-Steam'], ['4000', '1', '2']]

    def test_parse_args_defaults(self) -> None:
        args = main.parse_args([])
        assert args.app_id is None
        assert args.top == 100
        assert args.output == 'output.csv'
        assert args.quiet is False
        assert args.log_level == 'INFO'

    def test_parse_args_custom(self) -> None:
        args = main.parse_args(
            [
                '--app-id',
                '4000',
                '570',
                '--top',
                '10',
                '--output',
                'out.csv',
                '--quiet',
                '--log-level',
                'DEBUG',
            ],
        )
        assert args.app_id == [4000, 570]
        assert args.top == 10
        assert args.output == 'out.csv'
        assert args.quiet is True
        assert args.log_level == 'DEBUG'

    def test_parse_args_rejects_out_of_range_top(self) -> None:
        with pytest.raises(SystemExit):
            main.parse_args(['--top', '0'])

    def test_parse_args_version(self) -> None:
        with pytest.raises(SystemExit) as exc_info:
            main.parse_args(['--version'])
        assert exc_info.value.code == 0

    @mock.patch.object(main.time, 'sleep')
    @mock.patch.object(main.requests, 'get')
    def test_main(
        self,
        mock_get: mock.Mock,
        mock_sleep: mock.Mock,
    ) -> None:
        mock_get.return_value = build_response(ok=True, total_reviews=42)

        with tempfile.TemporaryDirectory() as tmp_dir:
            output_path = str(Path(tmp_dir) / 'output.csv')
            exit_code = main.main(
                ['--app-id', '4000', '--output', output_path, '--quiet'],
            )
            with Path(output_path).open(newline='') as csv_file:
                rows = list(csv.reader(csv_file))

        assert exit_code == 0
        assert rows == [['AppID', 'Steam', 'Non-Steam'], ['4000', '42', '42']]
        assert mock_sleep.called


if __name__ == '__main__':
    unittest.main()
