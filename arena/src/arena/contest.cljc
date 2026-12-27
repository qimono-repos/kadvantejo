(ns arena.contest
  "Ranks teams that hand in code instead of energies. The judge measured the energies."
  (:require [arena.grade :as g]))

(defn judge-instance [tolerance {:keys [energy reference uncertainty error_bar error electrons] :as r} n-electrons]
  (cond
    error (assoc r :verdict :failed)
    (> (g/abs* (- electrons n-electrons)) 1e-6) (assoc r :verdict :wrong-electrons)
    :else (assoc r
                 :miss (- energy reference)
                 :verdict (g/verdict {:id "i" :tolerance tolerance}
                                     {:energy reference :uncertainty uncertainty}
                                     {:task "i" :energy energy :error_bar error_bar :upper_bound true
                                      :cost {:core_seconds 0} :team {:model "-" :harness "-"}}))))

(defn summary [tolerance n-electrons {:keys [results] :as team}]
  (let [rs (mapv #(judge-instance tolerance % n-electrons) results)
        ok (filter :miss rs)]
    (assoc team :results rs
           :solved   (count (filter #(= :solved (:verdict %)) rs))
           :accurate (count (filter #(<= (g/abs* (:miss %)) tolerance) ok))
           :worst    (when (= (count ok) (count rs)) (apply max (map #(g/abs* (:miss %)) ok)))
           :cx       (when (seq ok) (apply max (map :cx ok))))))

(defn ranking
  "More instances solved, then more within tolerance, then fewer CX gates, then the
  smaller worst miss. House teams are shown and never ranked."
  [tolerance n-electrons teams]
  (->> teams
       (map #(summary tolerance n-electrons %))
       (sort-by (fn [{:keys [house solved accurate cx worst team]}]
                  [(if house 1 0) (- solved) (- accurate) (or cx 1e12) (or worst 1e12) team]))
       vec))
