from dataclasses import dataclass


@dataclass(frozen=True)
class Passage:
    start: int
    end: int
    text: str
    origin: str

    def readback(self, manuscript):
        return 0 <= self.start < self.end <= len(manuscript) and manuscript[self.start:self.end]==self.text


def catalogue_key(source):
    if not source["city"] or not source["edition"]:
        raise ValueError("馆藏索引缺少地区或版次")
    return f"{source['city']} / {source['published']} / {source['edition']} · 版 {source['page']}"



def link_reference(path, issue):
    if path["id"] != issue["id"]:
        raise ValueError("勘误引用与归档编号不符")
    return {
        **path,
        "title": issue["headline"],
        "published": issue["published"],
        "edition": issue["edition"],
        "locator": catalogue_key(issue),
    }
