import unittest
from datetime import datetime, date, timedelta
import random
from unittest.mock import patch
from social_publisher import publisher as p

class PublisherTest(unittest.TestCase):
    def test_excerpt_and_fit(self):
        row = p.normalize({"key":"n123456789abc","name":"小型AIを動かす",
             "body":"<p>小型AIでできる仕事の範囲を評価するために、実際の性能を調べた。</p><script>危険</script>"})
        self.assertNotIn("危険", row["body"])
        self.assertTrue(p.best_sentence(row["title"], row["body"]))
        posts = p.write_posts(row, False)
        self.assertEqual(set(posts), set(p.SERVICES))
        for channel, text in posts.items():
            self.assertLessEqual(len(text), p.SERVICES[channel])
            self.assertTrue(text.endswith(row["url"]))
    def test_long_bluesky_link_survives(self):
        url=p.BASE+"n123456789abc"
        self.assertTrue(p.fit("あ"*900, url, 275).endswith(url))
        self.assertEqual(len(p.fit("あ"*900, url, 275)),275)
    def test_excludes_paid_and_invalid(self):
        for row in [{"key":"n123456789abc","name":"paid","price":100},
                    {"key":"invalid","name":"invalid"},
                    {"key":"n123456789abc","name":"paid","is_paid":True}]:
            self.assertIsNone(p.normalize(row))
    def test_public_promotion_title_filter(self):
        self.assertFalse(p.eligible_title('左手首を痛めた｜12月4日の日誌'))
        self.assertFalse(p.eligible_title('12月4日の日誌'))
        self.assertTrue(p.eligible_title('量子コンピューター開発日誌'))
    def test_random_walk_bounds_and_variation(self):
        histories = []
        for seed in range(50):
            pages, cursor = p.archive_walk(random.Random(seed), 150, 300)
            self.assertEqual(len(pages), 4)
            self.assertTrue(all(1 <= v <= 300 for v in pages))
            self.assertEqual(cursor, pages[-1])
            histories.append(tuple(pages))
        self.assertGreater(len(set(histories)), 40)
        for seed in range(30):
            pages, _ = p.archive_walk(random.Random(seed), 1, 10)
            self.assertTrue(all(1 <= v <= 10 for v in pages))
    def test_weighted_selection_is_not_top_k(self):
        articles = [
            {"key":"1","title":"AIモデルの研究"},
            {"key":"2","title":"量子計算の実験"},
            {"key":"3","title":"日常のささやかな発見"},
        ]
        first = {}
        for seed in range(300):
            result = p.weighted_order(articles, ["ai"] * 10, random.Random(seed))
            self.assertEqual(len({x["key"] for x in result}), 3)
            first[result[0]["key"]] = first.get(result[0]["key"], 0) + 1
        self.assertEqual(set(first), {"1","2","3"})
        self.assertGreater(first["2"], first["1"])
    def test_slots_and_daily_cap(self):
        now=datetime(2026,12,26,0,17,tzinfo=p.MYT)
        rng=random.Random(2)
        slots=p.plan_slots(now.date(), now, rng, [])
        self.assertEqual(len(slots),2)
        self.assertIn(slots[0].hour,range(8,12))
        self.assertIn(slots[1].hour,range(17,21))
        self.assertGreater(slots[1]-slots[0],timedelta(hours=5))
        busy=[{"channelId":"a","text":p.BASE+"n123456789abc","dueAt":slots[0].isoformat()}]
        self.assertEqual(len(p.plan_slots(now.date(), now, rng, busy)),1)
        busy.append({"channelId":"a","text":p.BASE+"nabcdef123456","dueAt":slots[1].isoformat()})
        self.assertEqual(p.plan_slots(now.date(), now, rng, busy),[])
    def test_buffer_mutation_uses_automatic_schedule(self):
        api=p.Buffer("test")
        due=datetime(2026,12,26,10,0,tzinfo=p.MYT)
        with patch.object(api,"gql",return_value={"createPost":{"post":{"id":"fake"}}}) as gql:
            self.assertEqual(api.create("ch","text",due),"fake")
            sent=gql.call_args.args[1]["input"]
            self.assertEqual(sent["mode"],"customScheduled")
            self.assertEqual(sent["schedulingType"],"automatic")
            self.assertEqual(sent["dueAt"],"2026-12-26T02:00:00+00:00")
        with patch.object(api,"gql",return_value={"createPost":{"message":"no"}}):
            with self.assertRaises(p.ApiError):
                api.create("ch","text",due)
    def test_discover_never_reuses(self):
        fixture=[{"key":"n123456789abc","name":"old"},{"key":"nabcdef123456","name":"new"}]
        self.assertEqual([x["key"] for x in p.discover(random.Random(1),{"n123456789abc"},fixture)],["nabcdef123456"])

if __name__ == "__main__":
    unittest.main()
