# Executing jOOQ against SQLite

On 2026-12-19 we compiled and executed the Java fixture below on macOS
arm64 with Oracle GraalVM JDK 25.0.5.1. jOOQ OSS 3.21.10 used
`SQLDialect.SQLITE` and Xerial 3.55.0.0 reported SQLite 3.55.0, source ID
`2026-12-07 14:18:39 c63252be05c68d554991a6c822b67595ea358916c16f2c27d1c611000e56a985`.
Two in-memory connections received identical seeds. The first executed
the Java DSL and the second executed handwritten SQLite through
`DSLContext.fetch(String,...)`. They share a driver and engine. We then
[replayed 14 results with a .NET Native AOT executable](native-probe.md).

## Decisions from the run

**Use SQLite as the authority on returned rows.** With ids 1 through 5
inserted in order, the default Java upsert of id 2 to value 8 updated the
right row but returned **[5, 3]**. The generated insert lacked `RETURNING`.
The independent SQLite statement returned **[2, 8]**. Setting
`FetchTriggerValuesAfterReturning.NEVER` in the second upsert rendered
`RETURNING` and both sides returned **[2, 9]**. Keep both reference profiles.
The default observation is a regression detector. Kx must return the actual
affected row, including on the conflict-update path. Assert the post-state
separately from the returned row. See jOOQ's [SQLite insert
path](https://github.com/jOOQ/jOOQ/blob/3c58109e7ab69772de75e640852935ee7e284177/jOOQ/src/main/java/org/jooq/impl/AbstractDMLQuery.java),
[SQLite last insert rowid](https://sqlite.org/c3ref/last_insert_rowid.html)
and [SQLite RETURNING](https://sqlite.org/lang_returning.html).

**Test the exact edition and stage.** The `qualify` call compiled. Rendering
raised a `DataAccessException` requiring `transformQualify`. The equivalent
derived table with rank executed successfully. Test the C# rewrite against
that independent expected result. jOOQ documents both the [fluent
clause](https://www.jooq.org/doc/3.21/manual/sql-building/sql-statements/select-statement/qualify-clause/)
and the [edition boundary on the transform](https://www.jooq.org/doc/3.21/manual/sql-building/queryparts/sql-transformation/transform-qualify/).
In contrast, `forUpdate()` emitted SQL and SQLite rejected it with a syntax
error. Kx must reject the unsupported lock before dispatch. A rendering
snapshot alone misses both distinctions.

## Observations in execution order

Read the column order from each projection below. Binds are in occurrence
order as reported by [indexed parameter extraction](https://www.jooq.org/doc/3.21/manual/sql-building/bind-values/indexed-parameters/).
A dash denotes no binds on the measured statement.

| Case | Binds | Result or observable invariant |
| --- | --- | --- |
| bind | `2, 'A', 2, 2L, 1L` | `(3,9)`. One named parameter appears twice, limit and offset are Java Long. |
| top | — | [DISTINCT ON](https://www.jooq.org/doc/3.21/manual/sql-building/sql-statements/select-statement/select-clause/select-clause-distinct-on/) lowered to row number. Winners are `(A,7,2) (B,3,5)`. |
| ties | `1` | Manual rank filter retains `(A,7,2) (A,7,3) (B,3,5)`. |
| seek | `7,7,2,2` | Mixed descending and ascending keys expand the prefix. Page is `(3,7) (1,4)`. |
| window | `4` | Filtered cumulative counts in id order are `1,2,3,0,0`. |
| cte | `1,1,4` | Recursive union yields `1,2,3,4`. |
| sets | `'A',5` | Union all preserves both 7s in `3,4,7,7`. |
| anti | — | Correlated anti join becomes NOT EXISTS. Ids `1,4,5` include the NULL case. |
| nest | — | [MULTISET](https://www.jooq.org/doc/3.21/manual/sql-building/column-expressions/multiset-value-constructor/) yields JSON arrays decoded by jOOQ. Child counts by id are `1,2,2,0,1`. |
| upsert | `2,'A',9` | Native returning profile gives `(2,9)`. The preceding default mismatch is asserted separately. |
| update | `1,1` | `(1,5)` after the increment. |
| delete | `4` | `(4,NULL)` from the deleted row. |
| state | — | A duplicate primary key aborts the outer callback. No id 6 remains. Ids are `1,2,3,5`. |
| savepoint | — | A caught inner abort restores id 2. The outer insert of id 6 commits, leaving `1,2,3,5,6`. |

The final `fetchOne()` over group A raised `TooManyRowsException`.
The [transaction API](https://www.jooq.org/doc/3.21/manual/sql-execution/transaction-management/)
uses the supplied transaction scope for every nested statement. Java and
local SQLite evidence cannot establish host transaction support. Use the
[Wrangler probe](wrangler-probe.md) for the corresponding local D1 and
Durable Object replays. Its two arranged final-state readbacks exercise
query transport. Separate host-specific scenarios test transaction behavior.

## Reproduce

From this Plan checkout on macOS with JDK 25, execute the following in
one shell. All files remain in the disposable directory. The hash covers
UTF-8, LF, stdout only. Java's time-stamped diagnostic goes to stderr.
Repeated runs produced the same bytes. A failed assertion, changed
hash or missing line requires review before accepting a new baseline.

```sh
set -eu
plan="$PWD"
probe="$(mktemp -d)"
cd "$probe"
awk '/^```java$/ {copy=1; next} /^```$/ {copy=0} copy' \
    "$plan/docs/sqlite/research/jooq-probe.md" > Probe.java
for jar in \
  org/jooq/jooq/3.21.10/jooq-3.21.10.jar \
  org/xerial/sqlite-jdbc/3.55.0.0/sqlite-jdbc-3.55.0.0.jar \
  io/r2dbc/r2dbc-spi/1.0.0.RELEASE/r2dbc-spi-1.0.0.RELEASE.jar \
  org/reactivestreams/reactive-streams/1.0.4/reactive-streams-1.0.4.jar \
  jakarta/xml/bind/jakarta.xml.bind-api/4.0.2/jakarta.xml.bind-api-4.0.2.jar
do
  curl -fSsLO "https://repo.maven.apache.org/maven2/$jar"
done
shasum -a 256 -c - <<'HASHES'
0d6bcfe47763e85047acf7c398336dc84ff85ebcad0a7cb6f3b9d3e981245406  jakarta.xml.bind-api-4.0.2.jar
e02139e3f7538b969fccc0173650462b16bf60d909732a42b6f45f48f31a90cd  jooq-3.21.10.jar
a5846c59fea336431a4ae72ca14edbf5299b78486fa308eafb383f4ae0ea74e5  r2dbc-spi-1.0.0.RELEASE.jar
f75ca597789b3dac58f61857b9ac2e1034a68fa672db35055a8fb4509e325f28  reactive-streams-1.0.4.jar
e3c658125a6faf6399baa84bb4418c739f4eab8266be9648c0c1a0df97ec2c0f  sqlite-jdbc-3.55.0.0.jar
HASHES
javac -cp '*' Probe.java
java --enable-native-access=ALL-UNNAMED -Dorg.jooq.no-logo=true -Dorg.jooq.no-tips=true \
    -cp '.:*' Probe > probe.txt
shasum -a 256 -c - <<'HASHES'
c1bb322c115aebd102ef1fee525dc1b811c4ad0e3c5cae82e5fb5674e0d0b0ba  probe.txt
HASHES
grep '^ROW' probe.txt
```

### Disposable JVM fixture

The tiny text comparison is unambiguous only for these fixed small integers,
letters and NULLs. It does not prove codec correctness. The
[product oracle](../acceptance/oracle.md) requires typed comparisons, fresh
fixtures, trace capture and separately authored C# queries.

```java
import java.sql.DriverManager;
import java.util.Arrays;
import java.util.List;
import org.jooq.conf.FetchTriggerValuesAfterReturning;
import org.jooq.conf.Settings;
import org.jooq.*;
import org.jooq.conf.ParamType;
import org.jooq.exception.DataAccessException;
import org.jooq.exception.TooManyRowsException;
import static org.jooq.impl.DSL.*;

class Probe {
    static DSLContext d, ref;
    static Table<?> t = table(name("t"));
    static Field<Integer> id = field(name("id"), Integer.class);
    static Field<String> g = field(name("g"), String.class);
    static Field<Integer> v = field(name("v"), Integer.class);
    static void seed(DSLContext c) {
        c.execute("create table t(id integer primary key,g text not null,v integer)");
        c.execute("insert into t values(1,'A',4),(2,'A',7),(3,'A',7),(4,'B',null),(5,'B',3)");
    }
    static String rows(Result<?> r) { return Arrays.deepToString(r.intoArrays()); }
    static void check(Object got, Object expected) {
        if (!got.equals(expected)) throw new AssertionError(got + " vs " + expected);
    }
    static void test(String key, ResultQuery<?> q, String direct) {
        System.out.println(key + " " + q.getSQL(ParamType.INDEXED));
        var got = rows(q.fetch());
        check(got, rows(ref.fetch(direct)));
        System.out.println("ROW\t" + key + "\t" + q.getSQL(ParamType.INDEXED) + "\t" + got
                + q.getBindValues().stream().map(x -> "\t" + (x instanceof String ? "s" : "i") + x)
                .collect(java.util.stream.Collectors.joining()));
    }
    public static void main(String[] args) throws Exception {
        try (var a = DriverManager.getConnection("jdbc:sqlite::memory:");
             var b = DriverManager.getConnection("jdbc:sqlite::memory:")) {
            d = using(a, SQLDialect.SQLITE);
            ref = using(b, SQLDialect.SQLITE);
            System.out.println(Constants.VERSION + " " + d.fetchValue("select sqlite_source_id()"));
            seed(d);
            seed(ref);
            var x = param("x", 2);
            check(d.select(id, v.add(x)).from(t)
                 .where(g.eq("A").and(id.ge(x))).orderBy(id).limit(2).offset(1)
                 .getBindValues(), List.of(2, "A", 2, 2L, 1L));
            test("bind", d.select(id, v.add(x)).from(t)
                 .where(g.eq("A").and(id.ge(x))).orderBy(id).limit(2).offset(1),
                 "select id,v+2 from t where g='A' and id>=2 order by id limit 2 offset 1");
            test("top", d.select(g,v,id).distinctOn(g).from(t).orderBy(g,v.desc(),id),
                 "select g,v,id from t where id=(select id from t u where u.g=t.g order by v desc,id limit 1) order by g");
            try {
                d.select(g,v,id).from(t)
                 .qualify(rank().over(partitionBy(g).orderBy(v.desc())).le(1)).orderBy(g,id).getSQL();
                throw new AssertionError();
            } catch (DataAccessException ex) {
                check(ex.getMessage().contains("transformQualify"), true);
                System.out.println("qualify transformQualify");
            }
            var r = rank().over(partitionBy(g).orderBy(v.desc())).as("r");
            var ranked = select(g,v,id,r).from(t).asTable("ranked");
            test("ties", d.select(g,v,id).from(ranked).where(ranked.field(r).le(1)).orderBy(g,id),
                 "select g,v,id from t where v=(select max(v) from t u where u.g=t.g) order by g,id");
            test("seek", d.select(id,v).from(t).where(v.isNotNull())
                 .orderBy(v.desc(),id.asc()).seek(7,2).limit(2),
                 "select id,v from t where v<7 or (v=7 and id>2) order by v desc,id limit 2");
            test("window", d.select(id, count().filterWhere(v.ge(4))
                 .over(partitionBy(g).orderBy(id).rowsBetweenUnboundedPreceding().andCurrentRow()))
                 .from(t).orderBy(id),
                 "select id,(select count(*) from t u where u.g=t.g and u.id<=t.id and v>=4) from t order by id");
            var n = field(name("n"), Integer.class);
            var seq = name("seq").fields("n").as(select(val(1))
                 .unionAll(select(n.add(1)).from(name("seq")).where(n.lt(4))));
            test("cte", d.withRecursive(seq).select(n).from(seq).orderBy(n),
                 "values(1),(2),(3),(4)");
            test("sets", d.select(v).from(t).where(g.eq("A"))
                 .unionAll(select(v).from(t).where(id.eq(5))).orderBy(v),
                 "select v from t where v is not null order by v");
            var u = t.as("u");
            var uid = field(name("u","id"), Integer.class);
            var uv = field(name("u","v"), Integer.class);
            test("anti", d.select(id).from(t).leftAntiJoin(u)
                 .on(field(name("t","v"),Integer.class).eq(uv).and(uid.ne(field(name("t","id"),Integer.class))))
                 .orderBy(id),
                 "select id from t where v is null or v in (select v from t group by v having count(*)=1) order by id");
            var nested = d.select(id, multiset(select(uid,uv).from(u)
                 .where(uv.eq(field(name("t","v"),Integer.class))).orderBy(uid)).as("m")).from(t).orderBy(id);
            System.out.println("nest " + nested.getSQL(ParamType.INDEXED));
            var groups = nested.fetch();
            check(groups.getValues(id), List.of(1,2,3,4,5));
            var packed = new java.util.StringJoiner(", ", "[", "]");
            for (var row : groups) {
                var expected = ref.fetch("select id,v from t where v=(select v from t where id=?) order by id", row.value1());
                check(rows(row.value2()), rows(expected));
                packed.add("[" + row.value1() + ", " + rows(row.value2()).replace(" ", "") + "]");
            }
            System.out.println("ROW\tnest\t" + nested.getSQL(ParamType.INDEXED) + "\t" + packed);
            var upsert = d.insertInto(t,id,g,v).values(2,"A",8)
                 .onConflict(id).doUpdate().set(v,excluded(v)).returningResult(id,v);
            System.out.println("default " + upsert.getSQL());
            var actual = rows(upsert.fetch());
            check(actual, "[[5, 3]]");
            System.out.println("default result " + actual);
            check(rows(d.fetch("select id,v from t where id=2")), "[[2, 8]]");
            check(rows(ref.fetch("insert into t values(2,'A',8) on conflict(id) do update set v=excluded.v returning id,v")), "[[2, 8]]");
            var nat = using(a,SQLDialect.SQLITE,
                new Settings().withFetchTriggerValuesAfterReturning(FetchTriggerValuesAfterReturning.NEVER));
            test("upsert", nat.insertInto(t,id,g,v).values(2,"A",9)
                 .onConflict(id).doUpdate().set(v,excluded(v)).returningResult(id,v),
                 "insert into t values(2,'A',9) on conflict(id) do update set v=excluded.v returning id,v");
            test("update", d.update(t).set(v,v.add(1)).where(id.eq(1)).returningResult(id,v),
                 "update t set v=5 where id=1 returning id,v");
            test("delete", d.deleteFrom(t).where(id.eq(4)).returningResult(id,v),
                 "delete from t where id=4 returning id,v");
            try {
                d.transaction(tx -> {
                    tx.dsl().insertInto(t,id,g,v).values(6,"C",1).execute();
                    tx.dsl().insertInto(t,id,g,v).values(1,"C",2).execute();
                });
                throw new AssertionError();
            } catch (DataAccessException ex) {
                check(ex.getMessage().contains("SQLITE_CONSTRAINT_PRIMARYKEY"), true);
                System.out.println("rollback primary key");
            }
            test("state", d.select(id,g,v).from(t).orderBy(id),"select * from t order by id");
            d.transaction(tx -> {
                tx.dsl().insertInto(t,id,g,v).values(6,"C",1).execute();
                try {
                    tx.dsl().transaction(inner -> {
                        inner.dsl().deleteFrom(t).where(id.eq(2)).execute();
                        throw new IllegalStateException("abort");
                    });
                    throw new AssertionError();
                } catch (IllegalStateException ex) { check(ex.getMessage(),"abort"); }
            });
            ref.execute("insert into t values(6,'C',1)");
            test("savepoint", d.select(id,g,v).from(t).orderBy(id),"select * from t order by id");
            try {
                d.select(id).from(t).where(g.eq("A")).fetchOne();
                throw new AssertionError();
            } catch (TooManyRowsException ex) { System.out.println("many " + ex.getClass().getSimpleName()); }
            var lock = d.select(id).from(t).forUpdate();
            System.out.println("lock " + lock.getSQL());
            try { lock.fetch(); throw new AssertionError(); }
            catch (DataAccessException ex) {
                check(ex.getMessage().contains("syntax error"), true);
                System.out.println("lock syntax error");
            }
        }
    }
}
```

## Nullable keyset pagination

A separate JVM run compared every anchor of eight rows under all eight
orderings from value direction, NULL placement and id direction. The raw
SQLite sort supplied the reference. For an unlimited query, after means the
strict suffix and before means the strict prefix, both in declared order.

All 64 `seekAfter` calls matched. All 64 deprecated `seekBefore` calls in
**this specific nullable fixture** disagreed. For ascending value, NULLs
first and ascending id, the anchor `(NULL,1)` is first. The expected prefix
is empty. The observed ids were `3,4,5,6,7,8`. The source marks
[`seekBefore` deprecated](https://github.com/jOOQ/jOOQ/blob/3c58109e7ab69772de75e640852935ee7e284177/jOOQ/src/main/java/org/jooq/SelectSeekStep2.java)
and [upstream issue 7461](https://github.com/jOOQ/jOOQ/issues/7461)
explains that decision. Keep this test as a counterexample to automatic
golden generation. Kx must compare correctly in both directions, including
when either side of the cursor is NULL.

Use the same shell after the JVM reproduction. The expected Java compiler
deprecation diagnostic is specific to the observed legacy call. The
assertion at the end fingerprints this JVM behavior only. A Kx run requires
zero mismatches against the independent sort.

```sh
cd "$probe"
awk '/^```java title="Seek.java"$/ {copy=1; next} /^```$/ {copy=0} copy' \
    "$plan/docs/sqlite/research/jooq-probe.md" > Seek.java
javac -Xlint:deprecation -cp '*' Seek.java
java --enable-native-access=ALL-UNNAMED -Dorg.jooq.no-logo=true -Dorg.jooq.no-tips=true \
    -cp '.:*' Seek > seek.log
shasum -a 256 -c - <<'HASHES'
1283fdb90f29c2e21ebf4b3abf3197755d0bd25f611aa4ed745b400d01eb946a  seek.log
HASHES
tail -1 seek.log
```

```java title="Seek.java"
import java.sql.DriverManager;
import org.jooq.*;
import static org.jooq.impl.DSL.*;

class Seek {
    public static void main(String[] args) throws Exception {
        try (var a = DriverManager.getConnection("jdbc:sqlite::memory:")) {
            var d = using(a, SQLDialect.SQLITE);
            d.execute("create table t(id integer primary key,v integer)");
            d.execute("insert into t values(1,null),(2,null),(3,-1),(4,-1),(5,0),(6,0),(7,1),(8,1)");
            var id = field(name("id"), Integer.class);
            var v = field(name("v"), Integer.class);
            int cases = 0, wrongBefore = 0, wrongAfter = 0;
            for (int flags=0;flags<8;flags++) {
                var valueOrder = (flags&1)==0 ? v.asc() : v.desc();
                var nullOrder = (flags&2)==0 ? valueOrder.nullsFirst() : valueOrder.nullsLast();
                var idOrder = (flags&4)==0 ? id.asc() : id.desc();
                var t = table(name("t"));
                var sorted = d.fetch("select v,id from t order by v "
                    + ((flags&1)==0 ? "asc " : "desc ")
                    + ((flags&2)==0 ? "nulls first," : "nulls last,")
                    + ((flags&4)==0 ? "id asc" : "id desc"));
                var ids = sorted.getValues(1,Integer.class);
                for (int index=0;index<sorted.size();index++) {
                    Integer value = sorted.get(index).get(0,Integer.class);
                    Integer key = ids.get(index);
                    for (var before : new boolean[]{false,true}) {
                        var start = d.select(v,id).from(t).orderBy(nullOrder,idOrder);
                        var q = before ? start.seekBefore(value,key)
                                       : start.seekAfter(value,key);
                        var expected = before ? ids.subList(0,index) : ids.subList(index+1,sorted.size());
                        var actual = q.fetch();
                        cases++;
                        if (!actual.getValues(id).equals(expected)) {
                            if (before) wrongBefore++; else wrongAfter++;
                            System.out.println(flags + " " + index + " " + before + " " + q.getSQL() + " " + q.getBindValues()
                                + " expected=" + expected + " actual=" + actual.getValues(id));
                        }
                    }
                }
            }
            System.out.println(cases + " total, before errors=" + wrongBefore + ", after errors=" + wrongAfter);
            if (cases!=128 || wrongBefore!=64 || wrongAfter!=0) throw new AssertionError("baseline drift");
        }
    }
}
```
