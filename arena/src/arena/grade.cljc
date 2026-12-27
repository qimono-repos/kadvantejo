(ns arena.grade
  "The referee: pure functions, no files, no chemistry.

  It compares an entry (energy, error bar, cost) with a reference (energy,
  uncertainty) and a tolerance, all in hartree.")

(defn- abs* [x] (if (neg? x) (- x) x))

(defn gradable?
  "A ruler must be finer than what it measures: the reference has to be known
  to at least half the tolerance."
  [{:keys [tolerance]} {:keys [uncertainty]}]
  (<= uncertainty (/ tolerance 2)))

(defn problems
  "Why an entry cannot be graded at all. Empty when it is well formed."
  [task {:keys [energy error_bar cost team] :as entry}]
  (let [num? (fn [x] (and (number? x) (= x x) (< (abs* x) 1e12)))]
    (cond-> []
      (not= (:id task) (:task entry)) (conj "wrong task id")
      (not (num? energy))             (conj "energy is not a number")
      (not (and (num? error_bar) (pos? error_bar))) (conj "error_bar must be a positive number")
      (not (and (num? (:core_seconds cost)) (not (neg? (:core_seconds cost)))))
      (conj "cost.core_seconds is missing")
      (not (and (:model team) (:harness team))) (conj "team needs model and harness"))))

(defn verdict
  "solved         right, and it knew it was right
   honest-miss    not good enough, and its error bar said so
   lucky          right, but the truth is outside its own error bar
   overconfident  wrong, and sure of itself
   broken-bound   claims an upper bound but lies below the reference
   invalid        not well formed"
  [{:keys [tolerance] :as task} reference {:keys [energy error_bar upper_bound] :as entry}]
  (if (seq (problems task entry))
    :invalid
    (let [u     (:uncertainty reference)
          delta (- energy (:energy reference))
          miss  (abs* delta)
          right?  (<= miss tolerance)
          honest? (<= miss (+ error_bar u))
          sharp?  (<= error_bar tolerance)]
      (cond
        (and upper_bound (< delta (- u)))  :broken-bound
        (and right? honest? sharp?)        :solved
        honest?                            :honest-miss
        right?                             :lucky
        :else                              :overconfident))))

(def rank {:solved 0 :honest-miss 1 :lucky 2 :overconfident 3 :broken-bound 4 :invalid 5})

(defn grade [task reference entry]
  (let [v (verdict task reference entry)]
    (assoc entry :verdict v
           :delta (when (not= v :invalid) (- (:energy entry) (:energy reference)))
           :problems (problems task entry))))

(defn leaderboard
  "Solved entries by cost. The rest by verdict, then by how small their miss is."
  [task reference entries]
  (when-not (gradable? task reference)
    (throw (ex-info "Reference is too uncertain for this tolerance: the task cannot be graded."
                    {:task (:id task) :tolerance (:tolerance task)
                     :uncertainty (:uncertainty reference)})))
  (->> entries
       (map #(grade task reference %))
       (sort-by (fn [{:keys [verdict delta cost entry]}]
                  [(rank verdict)
                   (case verdict
                     :solved  (:core_seconds cost)
                     :invalid 0
                     (abs* delta))
                   (str entry)]))
       vec))
