# pairwise-fontscale-layout

## 领域

应用开发

## 主题

系统字号放大与布局

## 说明

布局按弹性单位、行高按文本测量、重排按字号变更。

## 目录

- `web/__init__.py`
- `web/fontscale.py`：15 个待实现函数，当前全部抛出 `NotImplementedError`
- `tests/test_fontscale.py`：15 个参数化用例
- `conftest.py`：把仓库根目录加入 `sys.path`

## 运行

```bash
python -m pytest -q
```

初始状态：15 个用例全部失败。
