(ns arena.sprint
  "Board of SPRINT. Run from arena/: npm run --silent sprint -- [DIR]
  DIR holds one folder per team: team.json (model, mode) and attempt-N.json from the judge."
  (:require ["fs" :as fs] ["path" :as path] [clojure.string :as str] [arena.main :as m]))

(defn summary [{:keys [results] :as attempt}]
  (assoc attempt
         :total  (count results)
         :solved (count (filter :solved results))
         :worst  (apply max (map :miss_kcal results))
         :cx     (apply max (map :cx results))))

(defn order
  "Most molecules solved, then fewest CX gates, then the smaller worst miss. With nothing
  solved the miss decides: an empty circuit has no gates, and must not win with that."
  [{:keys [solved cx worst]}]
  (if (pos? solved) [(- solved) cx worst] [0 worst cx]))

(defn best
  "A team's best attempt, judged on the public molecules only. Sealed results join it later."
  [attempts]
  (let [public (->> attempts (filter #(= "public" (:stage %))) (map summary) (sort-by order) first)
        sealed (first (filter #(and (= "sealed" (:stage %)) (= (:entry_sha256 public) (:entry_sha256 %))) attempts))]
    (when public
      (summary (update public :results into (:results sealed))))))

(defn ranking [teams]
  (->> teams (keep (fn [{:keys [attempts] :as t}] (some->> (best attempts) (merge (dissoc t :attempts)))))
       (sort-by order) vec))

(defn- load-team [dir team]
  (let [d (path/join dir team)
        info (path/join d "team.json")]
    (merge {:team team}
           (when (fs/existsSync info) (m/read-json info))
           {:attempts (->> (fs/readdirSync d) (filter #(re-matches #"attempt-\d+(-sealed)?\.json" %)) sort
                           (map #(m/read-json (path/join d %))))})))

(defn board [teams]
  (str/join "\n"
            (concat ["# SPRINT 1" ""
                     "Stretched N2, 12 qubits, at most 20 moves. Solved means within 1 kcal/mol. The judge finds the angles, measures the energy and counts the gates." ""
                     "| # | Team | Model and mode | Solved | Worst miss (kcal/mol) | CX gates | Moves | Attempt |"
                     "|---|---|---|---|---|---|---|---|"]
                    (map-indexed (fn [i {:keys [team model mode solved total worst cx moves attempt]}]
                                   (str "| " (inc i) " | " team " | " (or model "not recorded") ", " (or mode "not recorded")
                                        " | " solved "/" total " | " (.toFixed worst 2) " | " cx " | " moves " | "
                                        (last (str/split attempt #"-")) " |"))
                                 (ranking teams))
                    ["| to beat | house circuit, one UCCSD layer | not ranked | 1/2 | 1.35 | 966 | - | - |" ""])))

(defn -main [& [dir]]
  (let [dir (or dir "rounds/sprint-1/teams")]
    (println (board (when (fs/existsSync dir)
                      (->> (.readdirSync fs dir #js {:withFileTypes true}) (filter #(.isDirectory %))
                           (map #(.-name %)) sort (map #(load-team dir %))))))))
