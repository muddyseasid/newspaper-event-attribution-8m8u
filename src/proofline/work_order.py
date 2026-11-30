CODE = '3215'
PROJECT = '报纸版面补刊史料检索'
ROLE = '地方档案馆编目员'
UI = True
MODULES = {'issue_request': {'label': '版面检索意图',
                   'purpose': '解析刊期、馆藏地名和事件范围',
                   'core': 'question.py'},
 'imprint_archive': {'label': '版次目录快照',
                     'purpose': '按入档时点冻结版次，分开主证据和补刊图候选',
                     'core': 'snapshot.py'},
 'headline_postings': {'label': '标题及实体现代检索',
                       'purpose': '融合历史词表、标题和确切事件码召回',
                       'core': 'retrieval.py'},
 'errata_links': {'label': '勘误与补刊追链',
                  'purpose': '检查勘误关系的类型、时点和方向并展开来源',
                  'core': 'thread.py'},
 'edition_ranking': {'label': '版面结果分流',
                     'purpose': '按直接证据和链路衰减分数排序，同版面选代表',
                     'core': 'rank.py'},
 'archive_citations': {'label': '馆藏回读证据',
                       'purpose': '输出原文范围、目录定位、版次和补刊关联',
                       'core': 'folio.py'},
 'dossier_filing': {'label': '事件归卷建议',
                    'purpose': '按事件号与勘误链给出归卷、留待核和改卷移动建议',
                    'core': 'dossier.py'}}
