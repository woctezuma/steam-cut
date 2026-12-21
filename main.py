import argparse
import csv
import logging
import time
from itertools import islice
from pathlib import Path

import requests
import steamspypi

logger = logging.getLogger(__name__)

__version__ = '1.0.0'

REQUEST_DELAY_IN_SECONDS = 1
REQUEST_TIMEOUT_IN_SECONDS = 10
MAX_REQUEST_ATTEMPTS = 3

PURCHASE_TYPES = ['steam', 'non_steam_purchase']


def get_steam_api_url() -> str:
    return 'https://store.steampowered.com/ajaxappreviews/'


def get_top_app_ids(count: int = 100) -> list[int]:
    # Reference: https://github.com/woctezuma/steam-descriptions/blob/master/benchmark_utils.py

    data_request = {}
    data_request['request'] = 'top100in2weeks'

    data = steamspypi.download(data_request)

    return [int(app_id) for app_id in islice(data, count)]


def request_review_count(app_id: int, request_params: dict) -> requests.Response | None:
    try:
        return requests.get(
            get_steam_api_url() + str(app_id),
            params=request_params,
            timeout=REQUEST_TIMEOUT_IN_SECONDS,
        )
    except requests.RequestException:
        logger.exception('Request error for app %s', app_id)
        return None


def fetch_num_reviews(app_id: int, purchase_type: str) -> int:
    request_params = {
        'json': '1',
        'language': 'all',
        'purchase_type': purchase_type,
    }

    for attempt in range(1, MAX_REQUEST_ATTEMPTS + 1):
        resp_data = request_review_count(app_id, request_params)

        if resp_data is not None and resp_data.ok:
            result = resp_data.json()
            query_summary = result['query_summary']
            return int(query_summary['total_reviews'])

        status = resp_data.status_code if resp_data is not None else 'no response'
        logger.warning(
            'Failed attempt %d/%d for app %s (%s): %s',
            attempt,
            MAX_REQUEST_ATTEMPTS,
            app_id,
            purchase_type,
            status,
        )

        if attempt < MAX_REQUEST_ATTEMPTS:
            time.sleep(REQUEST_DELAY_IN_SECONDS)

    # If you reach this point, there is an issue. You might want to try again later, from this point onward.
    logger.error(
        'Giving up on app %s (%s) after %d attempts',
        app_id,
        purchase_type,
        MAX_REQUEST_ATTEMPTS,
    )
    return -1


def download_review_summary(
    input_app_ids: list[int] | None = None,
    *,
    verbose: bool = False,
) -> dict:
    # Reference: https://github.com/woctezuma/download-steam-reviews/blob/master/steamreviews/download_reviews.py

    if input_app_ids is None:
        input_app_ids = get_top_app_ids()

    review_summary = {}

    if verbose:
        print('AppID,Steam,Non-Steam')

    for app_id in input_app_ids:
        review_summary[app_id] = {
            purchase_type: fetch_num_reviews(app_id, purchase_type)
            for purchase_type in PURCHASE_TYPES
        }

        if verbose:
            print(
                '{},{},{}'.format(
                    app_id,
                    review_summary[app_id]['steam'],
                    review_summary[app_id]['non_steam_purchase'],
                ),
            )

        time.sleep(REQUEST_DELAY_IN_SECONDS)

    return review_summary


def write_review_summary_to_csv(review_summary: dict, output_path: str) -> None:
    with Path(output_path).open('w', newline='') as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(['AppID', 'Steam', 'Non-Steam'])
        for app_id, counts in review_summary.items():
            writer.writerow(
                [app_id, counts['steam'], counts['non_steam_purchase']],
            )


def parse_args(cli_args: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description='Fetch the number of Steam and non-Steam reviews for games.',
    )
    parser.add_argument(
        '--app-id',
        type=int,
        nargs='+',
        metavar='APP_ID',
        help='specific Steam app IDs to query (default: top apps from SteamSpy)',
    )
    parser.add_argument(
        '--top',
        type=int,
        default=100,
        help='number of top apps to fetch from SteamSpy, between 1 and 100 (default: 100)',
    )
    parser.add_argument(
        '--output',
        type=str,
        default='output.csv',
        help='path of the CSV output file (default: output.csv)',
    )
    parser.add_argument(
        '--quiet',
        action='store_true',
        help='do not print the per-app progress to stdout',
    )
    parser.add_argument(
        '--log-level',
        type=str,
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='verbosity of the retry and rate-limit logs (default: INFO)',
    )
    parser.add_argument(
        '--version',
        action='version',
        version=f'%(prog)s {__version__}',
        help='show the version and exit',
    )

    args = parser.parse_args(cli_args)

    if args.app_id is None and not 1 <= args.top <= 100:
        parser.error('--top must be between 1 and 100')

    return args


def main(cli_args: list[str] | None = None) -> int:
    args = parse_args(cli_args)

    logging.basicConfig(level=args.log_level, format='%(levelname)s: %(message)s')

    app_ids = args.app_id if args.app_id is not None else get_top_app_ids(args.top)

    review_summary = download_review_summary(
        input_app_ids=app_ids,
        verbose=not args.quiet,
    )

    write_review_summary_to_csv(review_summary, args.output)

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
