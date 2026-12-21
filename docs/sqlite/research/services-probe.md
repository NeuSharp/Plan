# Rebinding, plain SQL, parsing, metadata and CSV

On 2026-12-19 the pinned [jOOQ probe](jooq-probe.md) classpath and in-memory SQLite 3.55.0 produced the following observations. Replay from the same shell after `Probe.java`. Log messages on stderr are excluded.

```sh
cd "$probe"
awk '/^```java$/{on=1;next} /^```$/{on=0} on' \
    "$plan/docs/sqlite/research/services-probe.md" > Extra.java
javac -cp '*' Extra.java
java --enable-native-access=ALL-UNNAMED -Dorg.jooq.no-logo=true -Dorg.jooq.no-tips=true \
    -cp '.:*' Extra > services.txt
echo 'ee38593b6b30d4f48e4a21d33d65748c69b63a35d85157985c015c6a0ffcb455  services.txt' | shasum -a 256 -c -
```

```text
select ?, ?, '?', ? /* ? */ [10, 20, 30] [10, 20, ?, 30]
select ?, ?, ? [20, 10, 20] [20, 10, 20]
select ?, ?, ?, ? [20, 10, 10, 20] [20, 10, 10, 20]
select 1;select 2 -> ParserException
select 1; -> ParserException
select ?2,?1,?2 -> ParserException
select :k,:k -> select ?, ?
select null where 2 in () -> select null where 2 in ()
select 4 limit 2,3 -> select 4 limit 3 offset 2
[1, x]
[4, 7, 7]
[4, 7, 9]
2/3
3/2/1/0 [aa, cc]
3/2/1/1 [aa, cc, dd, ff]
```

The first three lines show the indexed render, bind occurrences and actual projection. A repeated colon label in a trusted template consumes two arguments. Braced indices are independent. Compare the parser's six lines separately. A successful parse here proves no execution. Run the numbered SQLite form with native slots as an extension control. The two distinct typed params share one flat extraction key. Binding by name updates both and binding by position then changes just the representative. The metadata line compares old and fresh field counts. The last two lines give processed, stored, ignored and error counts plus persisted values. Equal stored counts can mask different error policies.

Fixture source follows. Keep this out of the Kx package. Use independent controls and add the negative and resource cases from the pinned ARCH and SERV contracts.

```java
import static org.jooq.impl.DSL.*;
import org.jooq.*;
import java.sql.DriverManager;
public class Extra {
    public static void main(String[] args) throws Exception {
        try (var db = DriverManager.getConnection("jdbc:sqlite::memory:")) {
            var c = using(db, SQLDialect.SQLITE);
            var p = c.parser();
            var a = c.resultQuery("select :x, :x, '?', ? /* ? */", 10,20,30);
            var b = c.resultQuery("select {1}, {0}, {1}",val(10),val(20));
            var d = c.resultQuery("select {1}, ?, {0}, :x",val(10),val(20));
            for (var q: new ResultQuery<?>[] {a,b,d}) {
                System.out.println(c.render(q)+" "+c.extractBindValues(q)+" "+q.fetch().get(0).intoList());
            }
            for (String q: new String[]{"select 1;select 2","select 1;","select ?2,?1,?2","select :k,:k","select null where 2 in ()", "select 4 limit 2,3"}) {
                try { System.out.println(q+" -> "+c.render(p.parseQuery(q))); }
                catch(Exception e){System.out.println(q+" -> "+e.getClass().getSimpleName());}
            }
            c.execute("create table t(id integer primary key, v text)");
            var q=c.select(val(4),param("x",2),param("x",2));
            System.out.println(c.extractParams(q).keySet());
            q.bind("x", 7);
            System.out.println(c.extractBindValues(q));
            q.bind(2, 9);
            System.out.println(c.extractBindValues(q));
            var frozen=c.meta().snapshot();
            c.execute("alter table t add column z text");
            System.out.println(frozen.getTables("t").get(0).fields().length+"/"+c.meta().getTables("t").get(0).fields().length);
            c.execute("alter table t drop column z");
            var t=c.meta().getTables("t").get(0);
            var l=c.loadInto(t).onDuplicateKeyIgnore().loadCSV("id,v\n1,aa\n1,bb\n2,cc\n").fields(t.fields()).execute();
            System.out.println(l.processed()+"/"+l.stored()+"/"+l.ignored()+"/"+l.errors().size()+" "+c.fetch("select v from t order by id").getValues(0));
            var l2=c.loadInto(t).onErrorIgnore().loadCSV("id,v\n3,dd\n1,ee\n4,ff\n").fields(t.fields()).execute();
            System.out.println(l2.processed()+"/"+l2.stored()+"/"+l2.ignored()+"/"+l2.errors().size()+" "+c.fetch("select v from t order by id").getValues(0));
        }
    }
}
```
