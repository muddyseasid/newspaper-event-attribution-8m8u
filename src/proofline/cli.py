import argparse
import json
from pathlib import Path
import sys

from .exports import evidence_json, outcomes_jsonl, shortlist_csv
from .pipeline import cases, execute, replay
from .work_order import MODULES, PROJECT


def parser():
    root = argparse.ArgumentParser(description=PROJECT)
    commands = root.add_subparsers(dest='command', required=True)
    commands.add_parser('cases', help='列出内置业务单据')
    commands.add_parser('modules', help='列出业务子包')
    again = commands.add_parser('replay', help='复盘业务单据')
    again.add_argument('case', choices=('normal', 'edge', 'empty', 'filing'))
    again.add_argument('--query', help='改写样例查询')
    again.add_argument('--limit', type=int, default=30)
    stage = commands.add_parser('inspect', help='检查处理阶段')
    stage.add_argument('module', choices=MODULES)
    stage.add_argument('--case', choices=('normal', 'edge', 'empty', 'filing'), default='normal')
    request = commands.add_parser('run', help='执行本地 JSON 单据，- 表示标准输入')
    request.add_argument('file')
    export = commands.add_parser('export', help='导出候选或来源证据')
    export.add_argument('case', choices=('normal', 'edge', 'empty', 'filing'))
    export.add_argument('--format', choices=('csv', 'json', 'jsonl'), default='json')
    return root


def main(argv=None):
    interface = parser()
    arguments = interface.parse_args(argv)
    match arguments.command:
        case 'cases':
            output = {key: row['name'] for key, row in cases().items()}
        case 'modules':
            output = MODULES
        case 'inspect':
            output = replay(arguments.case, through=arguments.module)['stages'][arguments.module]
        case 'replay':
            output = replay(arguments.case, arguments.query, limit=arguments.limit)
        case 'run':
            raw = sys.stdin.read() if arguments.file == '-' else Path(arguments.file).read_text(encoding='utf-8')
            output = execute(json.loads(raw))
        case 'export':
            formats = {'csv': shortlist_csv, 'json': evidence_json, 'jsonl': outcomes_jsonl}
            sys.stdout.write(formats[arguments.format](replay(arguments.case)))
            return
    print(json.dumps(output, ensure_ascii=False, allow_nan=False, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (KeyError, ValueError, TypeError, OSError) as error:
        sys.stderr.write(str(error) + '\n')
        sys.exit(2)
