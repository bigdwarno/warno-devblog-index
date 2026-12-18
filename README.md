Here is my prompt:

```
OK; lets start from scratch. What we want to do is:

1. Take the list of cannonical names from waryes and hardcode it in the python file as a list of tags. In addition add to the list  DLC tags taken from this page: https://store.steampowered.com/dlc/1611600/WARNO/

- in addition create a mapping of which divisions are in which dlcs.

2. Do a fuzzy search whether each division is mentioned in a given article json; if so add a division tag. If it is a DLC division, add the DLC tag as well.
3. Allow searching for tags and selecting multiple tags in the resulting HTML
```


I'm now thinking I should use something like Laya: https://www.datacamp.com/blog/top-open-source-jev-alternatives?dc_referrer=https%3A%2F%2Fwww.google.com%2F the idea behind that library would be to quickly answer questions about each article, like is this tag appropriate for it?