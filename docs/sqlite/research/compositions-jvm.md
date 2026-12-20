# jOOQ OSS replay of the 256 compositions

On 2026-12-20 the [same 256 descriptors](compositions.md) ran against
jOOQ OSS 3.21.10, Xerial SQLite JDBC 3.55.0.0 and Oracle GraalVM JDK
25.0.5.1 on macOS arm64. Use the [five pinned JARs](jooq-probe.md#reproduce).
The Java program constructs real fluent chains. The expected values come
from the frozen row model and independent SQLite programs. The control
does not infer the expected result from jOOQ or read SQL from its renderer.

| Template | Mode 0, default profile | Mode 1, alternate fixture |
| --- | --- | --- |
| 0 correlated, 1 cycle, 2 sets and 5 multiset | 128 exact matches, including repeated children and the unmatched parent | No alternate needed |
| 3 qualify | All 32 failed at render with `Settings.transformQualify`. Parent state stayed intact. | Filter the private rank in an outer query. All 32 matched. |
| 4 seek | All 32 rendered the DISTINCT ON wrapper **with only the LIMIT bind**. The seek predicate disappeared and the page started with parent 1. | Derive the winners first, seek on the outer result. All 32 matched. |
| 6 upsert | All 32 INSERT SELECT conflict updates returned zero rows and applied the trigger. Distinguish this shape from the earlier [wrong last id on VALUES](jooq-probe.md#decisions-from-the-run). | Set only `FetchTriggerValuesAfterReturning.NEVER`. All 32 returned the correct row before the trigger. |
| 7 delete | All 32 deleted only id 1 because LIMIT applied to the repeated source. | Delete by membership in the ordered distinct target IDs. All 32 matched both returned bag and remaining rows. |

For example, `compose.seek.1.0` seeks after (−6,1,1) with limit 3.
Mode 0 bound only 3 and returned parents 1,2,3. Mode 1 bound
`[-6,-6,1,-6,1,1,3]` and returned parents 2,3,4. For
`compose.upsert.1.0` both modes stored 107 on id 2. Only mode 1
returned `[2,7]`. Each mode gets a fresh database and the same setup.
Keep the Java discrepancies as separate negative or divergent reference
keys. Require the unmodified C# fluent shapes to produce the independent
[answers](compositions.json), including a full three-component cursor.

## Reproduce

Run the [JVM probe](jooq-probe.md#reproduce) first and retain its absolute
`plan` and `probe` shell variables. Use a fresh temporary directory. The
excerpts are local research fixtures only. Kx consumes the cases through
the [NUKE oracle and differential suites](../acceptance/oracle.md#future-product-runner).
The text format below covers these small integer, NULL and nested cases
only. The product must additionally capture typed traces and actual binds.

```sh
set -eu
work="$(mktemp -d)"
cd "$work"
mkdir jar
for file in jooq-3.21.10.jar sqlite-jdbc-3.55.0.0.jar r2dbc-spi-1.0.0.RELEASE.jar \
            reactive-streams-1.0.4.jar jakarta.xml.bind-api-4.0.2.jar
do
  cp "$probe/$file" jar/
done
export PYTHONPATH="$plan/eng/ci"
doc="$plan/docs/sqlite/research/compositions-jvm.md"
awk '/^```java$/ {copy=1; next} /^```$/ {copy=0} copy' "$doc" > Compose.java
awk '/^```python$/ {copy=1; next} /^```$/ {copy=0} copy' "$doc" > verify.py
python3 - <<'PY' > input.tsv
from compositions import descriptor, program
for case in map(descriptor, range(256)):
    print(*(case[k] for k in ("id","template","depth","base","gap","take","step")),
          *program(case)["setup"], sep="\t")
PY
javac -cp 'jar/*' Compose.java
for pass in 1 2
do
  java --enable-native-access=ALL-UNNAMED -Dorg.jooq.no-logo=true -Dorg.jooq.no-tips=true \
    -cp '.:jar/*' Compose < input.tsv > output.tsv
  python3 verify.py
  shasum -a 256 -c - <<'HASHES'
d57b077f6fd46648285436a1005b1ee11d830ddf51a9a2a5c846f226bb61f2ac  input.tsv
e102701f8982b227e2a12172b78e5896d83034b804503ef0b2b5c048677254b9  output.tsv
HASHES
done
```

The transcript is UTF-8 with LF line endings. Its fields are case ID,
mode, projected rows or error stage, final parent rows and either rendered
SQL with reported binds or `-` when rendering failed. Keep Java stderr
separate. A difference in diagnostic text requires inspection even if
the semantic check passes.

## Disposable Java consumer

```java
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.sql.DriverManager;
import java.util.Arrays;
import org.jooq.*;
import org.jooq.conf.FetchTriggerValuesAfterReturning;
import org.jooq.conf.Settings;
import static org.jooq.impl.DSL.*;

class Compose {
    static Field<Integer> f(String... parts) {
        return field(name(parts), Integer.class);
    }
    static ResultQuery<?> build(DSLContext d, int k, int depth, int base,
                                int high, int take, int step, boolean alternate) {
        var p = table(name("p"));
        var b = table(name("b"));
        Table<?> src = switch(k) {
            case 0, 1, 5, 6 -> p;
            default -> b;
        };
        for (int i=0; i<depth; i++)
            src = select(asterisk()).from(src.as("d"+i)).asTable("q"+i);
        var t = src.as("t");
        var id = f("id");
        var x = f("x");
        var g = f("p");
        var n = f("n");
        var tid = f("t","id");
        switch (k) {
            case 0:
                var sub = selectCount().from(b.as("c"))
                    .where(f("c","p").eq(tid).and(f("c","x").ge(base)));
                return d.select(tid, f("z","id").as("child"), sub.asField("n"))
                    .from(t).leftJoin(b.as("z")).on(f("z","p").eq(tid))
                    .orderBy(tid, f("z","id"));
            case 1:
                var e = name("edge").fields("u","v").as(
                    select(inline(1),inline(2)).unionAll(select(inline(1),inline(3)))
                    .unionAll(select(inline(2),inline(4))).unionAll(select(inline(3),inline(4)))
                    .unionAll(select(inline(4),inline(1))));
                var v = f("e","v");
                var path = field(name("w","path"), String.class);
                var label = v.cast(String.class).concat(inline(","));
                var walk = name("walk").fields("id","path","level").as(
                    select(tid,inline(",1,"),inline(0)).from(t).where(tid.eq(inline(1)))
                    .unionAll(select(v,path.concat(label),f("w","level").add(inline(1)))
                    .from(table(name("walk")).as("w")).join(e.as("e")).on(f("e","u").eq(f("w","id")))
                    .where(position(path,inline(",").concat(label)).eq(inline(0)))));
                return d.withRecursive(e,walk).select(id.add(base).as("id"),f("level"))
                    .from(walk).orderBy(f("level"),id);
            case 2:
                return d.select(x).from(t).orderBy(id).limit(take)
                    .unionAll(select(x).from(b).orderBy(id.desc()).limit(take)).orderBy(x);
            case 3:
                var rn = rowNumber().over(orderBy(count().desc(),g));
                var total = sum(count()).over().as("total");
                if (!alternate)
                    return d.select(g,count().as("n"),total).from(t).groupBy(g)
                        .qualify(rn.le(take)).orderBy(rn);
                var groups = select(g,count().as("n"),total,rn.as("rn"))
                    .from(t).groupBy(g).asTable("g");
                return d.select(g,n,f("total")).from(groups).where(f("rn").le(take)).orderBy(f("rn"));
            case 4:
                var winner = select(g,x,id).distinctOn(g).from(t)
                    .orderBy(x.desc().nullsLast(),g.asc(),id.asc());
                if (!alternate)
                    return d.select(g,x,id).distinctOn(g).from(t)
                        .orderBy(x.desc().nullsLast(),g.asc(),id.asc()).seek(high,1,1).limit(take);
                return d.select(g,x,id).from(winner.asTable("w"))
                    .orderBy(x.desc().nullsLast(),g.asc(),id.asc()).seek(high,1,1).limit(take);
            case 5:
                return d.select(tid,multiset(select(x).from(b).where(g.eq(tid)).orderBy(id)).as("bag"))
                    .from(t).orderBy(tid);
            case 6:
                return d.insertInto(p,id,n).select(select(tid,val(step)).from(t).where(tid.eq(2)))
                    .onConflict(id).doUpdate().set(n,n.add(excluded(n))).returningResult(id,n);
            case 7:
                var pid = f("p","id");
                if (!alternate)
                    return d.deleteFrom(p).using(t).where(pid.eq(f("t","p")))
                        .orderBy(pid).limit(take).returningResult(id);
                return d.deleteFrom(p).where(id.in(selectDistinct(pid).from(p).join(t)
                    .on(pid.eq(f("t","p"))).orderBy(pid).limit(take))).returningResult(id);
            default: throw new AssertionError();
        }
    }
    static String rows(Result<?> r) {
        Object[][] cells = r.intoArrays();
        for (var row : cells)
            for (int j=0; j<row.length; j++)
                if (row[j] instanceof Result<?> nested)
                    row[j] = "\"" + rows(nested) + "\"";
        return Arrays.deepToString(cells).replace(" ", "");
    }
    public static void main(String[] args) throws Exception {
        var input = new BufferedReader(new InputStreamReader(System.in));
        String line;
        while ((line = input.readLine()) != null) {
            var parts = line.split("\t");
            int k = Integer.parseInt(parts[1]), depth = Integer.parseInt(parts[2]);
            int base = Integer.parseInt(parts[3]), high = base+Integer.parseInt(parts[4]);
            int take = Integer.parseInt(parts[5]), step = Integer.parseInt(parts[6]);
            for (int mode = 0; mode < ((k==3 || k==4 || k==6 || k==7)?2:1); mode++) {
                var settings = new Settings();
                if (k==6 && mode==1)
                    settings.withFetchTriggerValuesAfterReturning(FetchTriggerValuesAfterReturning.NEVER);
                try (var cn = DriverManager.getConnection("jdbc:sqlite::memory:")) {
                    var d = using(cn, SQLDialect.SQLITE, settings);
                    for (int j=7; j<parts.length; j++) d.execute(parts[j]);
                    var query = build(d,k,depth,base,high,take,step,mode==1);
                    String sql = "-", result;
                    try {
                        sql = query.getSQL() + "|" + query.getBindValues();
                        result = rows(query.fetch());
                    } catch (org.jooq.exception.DataAccessException ex) {
                        result = (sql.equals("-")?"render":"execute") + ":" + ex.getMessage();
                    }
                    System.out.println(parts[0] + "\t" + mode + "\t" + result.replace("\n"," ") + "\t"
                        + rows(d.fetch("select id,n from p order by id")) + "\t" + sql);
                }
            }
        }
    }
}
```

## Independent comparison

```python
import json
from pathlib import Path
from compositions import descriptor, expected
rows = iter(Path("output.tsv").read_text().splitlines())
for case in map(descriptor, range(256)):
    ref = expected(case)
    k = case["template"]
    for mode in range(2 if k in (3,4,6,7) else 1):
        key, variant, raw, final, sql = next(rows).split("\t")
        assert (key,int(variant)) == (case["id"],mode)
        data = ref["rows"]
        after = ref["after"]
        if mode == 0:
            if k == 3:
                assert raw.startswith("render:") and "Settings.transformQualify" in raw and sql == "-"
                assert json.loads(final) == after
                continue
            if k == 4:
                data = ([[1,case["base"]+case["gap"],1]]+data)[:case["take"]]
                assert sql.endswith("|["+str(case["take"])+"]")
            if k == 6:
                data = []
                assert "returning" not in sql
            if k == 7:
                data = [[1]]
                after = [[2,case["base"]+case["gap"]],[3,case["base"]-case["gap"]],[4,None],after[-1]]
        result = json.loads(raw)
        if k in (6,7): result.sort()
        assert (result, json.loads(final)) == (data, after), (key,mode,result,data,final,after)
assert next(rows,None) is None
print("384 verified")
```
